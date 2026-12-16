"""py4d_fork.py: PY4d's fork test at the end of turn (modules master plan, row PY4d: "the fork test at the end of turn (the reverted
answers cut at their `</think>`)"). Arms `py4a` (smoke_l4.PY4A, --code-check) and `py4d` (smoke_l4.PY4D, --code-check --code-return),
run from a frozen tree (--tree, a clean checkout of the commit the integration gate stamped), the same forks, prompt and seeds.

  bank   CPU, no engine. Every stored answer of a --code-check arm that finished `stop` and whose final reply the act of --code-return
         would send back (code_check.returned_fact: the reply's value by the set's own scorer against the box value by the set's `==`,
         unequal; then the trust gate's `return` on the form program output) is a fork. The prefix is the answer's tokens through its
         last `</think>` (Rollout.answer_start), so the stored reply is not in it and both arms write the reply, and anything after,
         with the same seeds. Each fork carries what its thinking already had: an applied (a) step back, its steered value done, a close
         (the fork record has no event before the cut, so the class and the stop rule read these). An answer whose ids cannot be cut
         there (an empty reply, a second `</think>`, ids that do not decode to the stored text) is not banked and is listed in the
         summary's `not_banked` with its reason (cut_refusal); the bank goes on (until 2026-12-05 the empty reply and the decode
         check aborted the whole bank, and the second-`</think>` check could never fire: an answer with two was banked, cut at its last).
  run   one arm over a bank, through the token channel and tir4b's own stream service with the arm's flags parsed from the frozen
         tree's scripts/colab/smoke_l4.py by tir4b's own parser (so the flags run are the flags reported). Harness instrumentation, not
         MIP: a fork whose thinking had an applied (a) act gets its reader's latch set as the live reader's was at `</think>`
         (`acted`, one check act), so a return re-arms it exactly as live; and every reply a return cuts is kept (`cut/records.json`),
         so the API reader can read the replies software sent back (a return on a reply the reader calls the gold's is a misread).
  read   CPU. The pairs (the same fork and seed in both arms), rule and reader; the stop conditions, set before reading.

Values are compared in code only; the result files hold ids and counts (the bank and the records stay in the work folder: they hold
the question, the gold and the text). 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer."""
import argparse
import hashlib
import json
import os
import sys
import time
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
# py4e / py4de (PY4e, ruling 15): py4a / py4d with --code-ban, on the same bank (the step backs of the stored thinking seeded).
# py4e-ref / py4de-ref: the reference of each ban arm at the ban's cadence. While --code-ban is armed every reply token is a request
# of its own with its own seed (seed + reseed + len(out)), so plain py4a / py4d would part from the ban arm at the reply's second
# token even where nothing is banned. The reference runs the ban arm's own flags and code (its arming, its one-token requests, its
# seeds), the ban's ids computed and withheld (CadenceRollout): py4a (py4d) at the ban's cadence, never called plain py4a (py4d).
# py4eal / py4eal-ref (PY4e on the answer acts, 2026-12-04): py4e with MIP-Antiloop's acts (smoke_l4.PY4E_AL = ANTILOOP +
# --code-check --code-ban), so a reply that loops at the answer slot after a ban is rewound and then closed with the cue, the ban
# still armed after it (the order at one step: tir4b.Rollout.bias carries the ban, take() reads the loop, the next request bans
# again); its reference at the ban's cadence as py4e-ref.
# py4fal / py4fal-ref (PY4f, ruling 15 as PY4e; modules plan PY4f): smoke_l4.PY4F_AL = PY4E_AL with --code-ban-read in place of
# --code-ban (code_check.CodeBanRead: the ban's membership test the scorer's own reading); its reference the same flags and code, the
# CodeBanRead ban computed and withheld at the same one-token cadence (CadenceRollout, unchanged: tir4b.Rollout.code_ban_step picks
# the class from the arm).
# py4fta / py4fta-ref (PY4f-tc, 2026-12-11; PB-37's second shape): smoke_l4.PY4F_AL_TA = PY4F_AL with --turn-anchor (the answer-turn
# loop reads start where the phase last became `answer`, tir4b.Rollout.answer_anchor), so a reply that writes `</think>` each round
# reaches the answer acts; its reference as py4fal-ref. The anchor is carried only on these two arms: every other arm is built as before
# (make_arm passes turn_anchor to tir4b.Arm only when set, so a frozen tree from before the flag builds its arms unchanged).
ARM_SETS = {'py4a': 'PY4A', 'py4d': 'PY4D', 'py4e': 'PY4E', 'py4de': 'PY4DE', 'py4e-ref': 'PY4E', 'py4de-ref': 'PY4DE',
            'py4eal': 'PY4E_AL', 'py4eal-ref': 'PY4E_AL', 'py4fal': 'PY4F_AL', 'py4fal-ref': 'PY4F_AL',
            'py4fta': 'PY4F_AL_TA', 'py4fta-ref': 'PY4F_AL_TA'}
REFERENCE = {'py4e': 'py4e-ref', 'py4de': 'py4de-ref', 'py4eal': 'py4eal-ref',
             'py4fal': 'py4fal-ref', 'py4fta': 'py4fta-ref'}   # each ban arm and the reference read-ban pairs it with
READ_ARMS = ('py4fal', 'py4fal-ref', 'py4fta', 'py4fta-ref')   # the arms whose ban is --code-ban-read (CodeBanRead), not --code-ban
ANCHOR_ARMS = ('py4fta', 'py4fta-ref')   # the arms with --turn-anchor (PY4f-tc); no other arm may set it
ANSWER_ACTS = ('guard_progress', 'loop_close', 'answer_close', 'answer_rewind', 'early_cycle', 'shape_cap', 'cover_cap')
SHADOW_KIND = 'code ban withheld'   # a reference's step that would have carried the ban (kept apart from the events: no touch)
# PY4f-tc stage A's runaway stop (read rules addendum A5, corrected 2026-12-12, item 7; py4f-r2-plan.md): a cut answer that has written
# RUNAWAY_TOKENS since its last answer act with no finish is stopped and recorded `loop uncaught` (wrong in the read, its ids kept for a
# replay). Source of the constant: two full `--cover-cap 32768` windows (2 x 32,768), so every read the arm carries (the repeat check
# at CHUNK cadence, the shape cap, the cover cap over its whole window) has had its chance on text written after the act. A stop, not
# a token cap: it counts from the last act, never from the answer's start, and only on rollouts cmd_run builds from cut rows.
RUNAWAY_TOKENS = 2 * 32768
RUNAWAY_FINISH = 'loop uncaught'
RUNAWAY_ACTS = ('answer rewind', 'answer close')   # the acts the count restarts from (the answer-turn acts fire_cut and turn_acts read)
# The finishes the read counts wrong on rule and reader, whatever the rule says of the text (A5's rule d: `length`, an answer that ran
# to the context; and the runaway stop's `loop uncaught`); the stored rule verdict stays as a diagnostic column.
WRONG_FINISHES = ('length', RUNAWAY_FINISH)


def is_reference(arm):
    return arm in REFERENCE.values()


# The waits between connects that failed before a byte was sent (s): doubling from 1 s, capped at 60 s, 9 waits (10 connects, ~4 min
# in all). A cost argument: WinError 10055 (WSAENOBUFS) clears as the client's closed sockets leave TIME_WAIT, 120 s by Windows'
# default TcpTimedWaitDelay, so ~4 min spans two of those; past that the run stops as it did before.
CONNECT_WAITS = (1, 2, 4, 8, 16, 32, 60, 60, 60)


def connect_retry_post(server_url, post_waiting, sleep=time.sleep, log=None, http_send=None):
    """The post drive_http calls (harness, not MIP): fork_probe._make_http_post's request (the same URL, method, headers in urllib's
    order, Connection: close, body, timeout 3600 s, JSON reply, a non-2xx raised as urllib.error.HTTPError through post_waiting) sent
    with http.client so connect() runs apart from the send. A ban arm asks once per reply token, a new socket each, and a live fork run
    died at 22 of 38 answers on URLError WinError 10055 at connect (2026-12-05). A connect() that fails has sent nothing, so it is
    retried after CONNECT_WAITS, each retry logged with the request's mip_id and seed; ConnectionRefusedError only once the server has
    answered a request in this run (on Windows a full accept backlog refuses too; before any answer a refusal is a server that is not
    up, raised at once). Once the request bytes went out, nothing is sent again (the channel's planner may have taken tokens): an
    OSError while sending is raised as urllib.error.URLError, one while reading the reply raw, as urlopen did. No keep-alive: a reused
    socket that went stale fails at send, where whether the server took the request cannot be told. No proxy (urllib reads the
    system's; the server is local). post_waiting: the frozen tree's tir4b.post_waiting.
    http_send (PB-41, 2026-12-15): the frozen tree's tir4b.http_send when it has one. Then the post is that function, so the fork path and
    tir4b's own runs share one rule: sent again after the tree's SEND_WAITS when connect() failed or when the WRITE of the request raised
    a ConnectionError (WinError 10053 / 10054, a broken pipe: the body was not all handed to the socket, so llama-server never ran the
    handler), never once the request was written whole, a time-out never; every resend logged with mip_id and seed. None (a tree from
    before PB-41's fix, run-02fd0be among them): the policy above, unchanged, so an older frozen tree runs as it did."""
    if http_send is not None:
        send_tree = http_send(server_url, sleep=sleep, log=log)
        return lambda body: post_waiting(send_tree, body)
    import http.client
    import io
    import urllib.error
    import urllib.parse
    import urllib.request
    url = server_url.rstrip('/') + '/completion'
    parts = urllib.parse.urlsplit(url)
    if parts.scheme != 'http':
        raise SystemExit(f'--server {server_url}: http only')
    selector = parts.path + (f'?{parts.query}' if parts.query else '')
    agent = f'Python-urllib/{urllib.request.__version__}'
    log = log or (lambda m: print(m, file=sys.stderr, flush=True))
    answered = [False]

    def send(body):
        data = json.dumps(body).encode('utf-8')
        # urllib's headers as AbstractHTTPHandler.do_open builds them (http.client puts Accept-Encoding: identity first)
        headers = {'Content-Length': str(len(data)), 'Host': parts.netloc, 'User-Agent': agent,
                   'Content-Type': 'application/json', 'Connection': 'close'}
        for i in range(len(CONNECT_WAITS) + 1):
            conn = http.client.HTTPConnection(parts.hostname, parts.port or 80, timeout=3600)
            try:
                conn.connect()
            except OSError as e:
                conn.close()
                if i == len(CONNECT_WAITS) or (isinstance(e, ConnectionRefusedError) and not answered[0]):
                    raise urllib.error.URLError(e)
                log(f'connect to {parts.netloc} failed before the request was sent ({e!r}, winerror {getattr(e, "winerror", None)}); '
                    f'connect again in {CONNECT_WAITS[i]} s ({i + 1} of {len(CONNECT_WAITS)}), mip_id {body.get("mip_id", "no mip_id")} '
                    f'seed {body.get("seed")}')
                sleep(CONNECT_WAITS[i])
                continue
            try:
                try:
                    conn.request('POST', selector, data, headers)
                except OSError as e:
                    raise urllib.error.URLError(e)
                reply = conn.getresponse()
                payload = reply.read()
            finally:
                conn.close()
            if not 200 <= reply.status < 300:
                raise urllib.error.HTTPError(url, reply.status, reply.reason, reply.headers, io.BytesIO(payload))
            answered[0] = True
            return json.loads(payload.decode('utf-8'))

    return lambda body: post_waiting(send, body)


def tree_post(T, server_url, log=None):
    """The post `run` gives drive_http: connect_retry_post with the frozen tree's post_waiting, and its http_send when the tree has one."""
    return connect_retry_post(server_url, T.post_waiting, log=log, http_send=getattr(T, 'http_send', None))


# the flags of tir4b's parser these two arms may set; any other flag smoke_l4 adds stops the runner (the Arm below would not carry it)
KNOWN = {'channel', 'stream_detect', 'unified_detect', 'loop_onset', 'sandbox_gate', 'exact_score', 'code_check', 'code_return',
         'code_ban', 'code_ban_read', 'turn_anchor', *ANSWER_ACTS}


def ban_armed(args):
    """True when the parsed flags arm a ban after `</think>`: --code-ban (PY4e) or --code-ban-read (PY4f)."""
    return bool(getattr(args, 'code_ban', False) or getattr(args, 'code_ban_read', False))


def use_tree(tree):
    """Put the frozen tree first on the import path and check that tools.igc comes from it (a stale import from the repository would
    run other code under the frozen tree's name)."""
    tree = Path(tree).resolve()
    if str(tree) not in sys.path:
        sys.path.insert(0, str(tree))
    from tools.igc import tir4b
    got = Path(tir4b.__file__).resolve()
    if tree not in got.parents:
        raise SystemExit(f'tools.igc.tir4b comes from {got}, not from the tree {tree}')
    return got


def _events_of(rec):
    from tools.igc import code_check as CC
    ev = rec.get('events') or ()
    step = any(e.get('kind') == CC.KIND and e.get('applied') for e in ev)
    steer = any(e.get('kind') == 'steered value' and e.get('what') == CC.KIND and e.get('done') for e in ev)
    close = any(e.get('kind') == 'verified candidate close' and e.get('route') == CC.FORM for e in ev)
    return step, steer, close


def step_backs(rec):
    """The applied step backs of the stored thinking (kind, code_check, stated): the values proved false that the cut text no longer
    holds, which --code-ban reads from the events (the fork row carries no event before the cut; build_fork seeds them)."""
    from tools.igc import code_check as CC
    return [dict(kind=CC.KIND, code_check=e.get('code_check'), stated=e.get('stated')) for e in rec.get('events') or ()
            if e.get('kind') == CC.KIND and e.get('applied') and e.get('stated') is not None]


def category(step, steer, close):
    if close:
        return 'closed on the box value'
    if step and steer:
        return 'reverted after a step back (box value steered)'
    if step:
        return 'step back, steer not done'
    return 'never touched by (a)'


NOT_BANKED = 'not banked: '


def cut_refusal(out, cut, prefix, rec, think_close, tok):
    """Why the stored ids of one answer cannot be cut into a fork at its last `</think>`, or None. An answer refused here is not banked
    and is listed with its reason (the bank never aborts on one answer; written 2026-12-05, before any answer of PY4e's final half
    existed): `empty_reply` (no token after the last `</think>`), `second_think_close` (more than one `</think>` in the answer: the
    prefix would hold an earlier reply), `ids_text_mismatch` (the prefix does not decode to text ending at `</think>`, or the ids do not
    decode to the stored text)."""
    if not out[cut + 1:]:
        return 'empty_reply'
    if out.count(think_close) > 1:
        return 'second_think_close'
    if tok is not None and (not tok.decode(prefix).endswith('</think>') or tok.decode(out) != rec['text']):
        return 'ids_text_mismatch'
    return None


def fork_of(answer, rec, row, box, think_close, tok=None):
    """The fork row of one stored answer, or (None, why). `answer`: ids.jsonl's line (prompt_ids, out_ids, spans); `rec` its record."""
    from tools.igc import code_check as CC
    from tools.igc import trust_gate
    if rec.get('finish') != 'stop':
        return None, f"finish {rec.get('finish')}"
    if box is None:
        return None, 'no box record'
    got = CC.returned_fact(rec.get('text') or '', box)
    if got.fact is None:
        return None, f'stands: {got.why}'
    ok, why = trust_gate.program_act_allowed('return', row.get('question') or '', got.stated, box)
    if not ok:
        return None, f'gate refused: {why}'
    out = list(answer['out_ids'])
    cut = max((j for j, t in enumerate(out) if t == think_close), default=-1)
    if cut < 0:
        return None, 'no </think>'
    prefix = out[:cut + 1]
    why = cut_refusal(out, cut, prefix, rec, think_close, tok)
    if why:
        return None, NOT_BANKED + why
    step, steer, close = _events_of(rec)
    return dict(
        id=row['id'], sample=int(rec.get('sample', 0)), suite=row.get('suite'), question=row['question'], answer=row['answer'],
        prompt_ids=list(answer['prompt_ids']), prefix_ids=prefix,
        prefix_spans=[list(sp) for sp in (answer.get('spans') or []) if sp[1] <= len(prefix)],
        box=box, orig_right=bool(rec.get('right')), orig_finish=rec.get('finish'), orig_tokens=rec.get('tokens'),
        prefix_tokens=len(prefix), reply_tokens=len(out) - len(prefix), prefix_acted=bool(step or close),
        prefix_steer_done=bool(steer), prefix_closed=bool(close), category=category(step, steer, close),
        prefix_step_backs=step_backs(rec),
        fork_kind='code_reply'), 'fork'


def build_bank(arm_dirs, rows, box, think_close, tok=None):
    """(forks, why, not_banked): not_banked lists each answer refused at the cut ({key: 'id#sample', reason}), in the records' order."""
    forks, why, not_banked = [], Counter(), []
    for d in arm_dirs:
        recs = {(x['id'], int(x.get('sample', 0))): x for x in json.loads((Path(d) / 'records.json').read_text(encoding='utf-8'))}
        for line in (Path(d) / 'ids.jsonl').read_text(encoding='utf-8').splitlines():
            if not line.strip():
                continue
            a = json.loads(line)
            rec = recs[(a['id'], int(a.get('sample', 0)))]
            f, w = fork_of(a, rec, rows[a['id']], box.get(a['id']), think_close, tok)
            why[w + (', ended right' if rec.get('right') else ', ended wrong')] += 1
            if w.startswith(NOT_BANKED) or w == 'no </think>':   # a reply the box proves false that the cut cannot reach
                not_banked.append(dict(key=f"{a['id']}#{int(a.get('sample', 0))}",
                                       reason=w[len(NOT_BANKED):] if w.startswith(NOT_BANKED) else 'no_think_close'))
            if f is not None:
                f['chunk'] = Path(d).parent.name
                forks.append(f)
    return forks, why, not_banked


def not_banked_summary(not_banked):
    """The summary keys of the answers refused at the cut; none when the list is empty, so a bank with none writes as before."""
    if not not_banked:
        return {}
    return dict(not_banked=list(not_banked), not_banked_by_reason=dict(Counter(x['reason'] for x in not_banked)))


def bank_summary(forks, why, not_banked=()):
    q = lambda sel: len({f['id'] for f in sel})   # noqa: E731
    cats = sorted({f['category'] for f in forks})
    return dict(
        forks=len(forks), questions=q(forks), orig_right=sum(f['orig_right'] for f in forks),
        by_category={c: dict(answers=sum(f['category'] == c for f in forks), questions=q([f for f in forks if f['category'] == c]))
                     for c in cats},
        by_chunk=dict(Counter(f['chunk'] for f in forks)), every_answer=dict(why),
        reply_tokens=sum(f['reply_tokens'] for f in forks), prefix_tokens=sum(f['prefix_tokens'] for f in forks),
        ids=sorted(f"{f['id']}#{f['sample']}" for f in forks), **not_banked_summary(not_banked))


def cmd_bank(a):
    use_tree(a.tree)
    from transformers import AutoTokenizer
    from tools.igc.tir4b import Ids
    tok = AutoTokenizer.from_pretrained(a.model)
    ids = Ids(tok, [tok.eos_token_id])
    rows = {}
    for p in a.rows:
        for line in Path(p).read_text(encoding='utf-8').splitlines():
            if line.strip():
                r = json.loads(line)
                rows[r['id']] = r
    box = json.loads(Path(a.box).read_text(encoding='utf-8'))
    forks, why, not_banked = build_bank(a.arm_dirs, rows, box, ids.think_close, tok)
    if a.only:
        keep = set(a.only)
        forks = [f for f in forks if f"{f['id']}#{f['sample']}" in keep]
        missing = keep - {f"{f['id']}#{f['sample']}" for f in forks}
        if missing:
            raise SystemExit(f'--only: not forks: {sorted(missing)}')
    for k in a.must or ():
        if k not in {f"{f['id']}#{f['sample']}" for f in forks}:
            raise SystemExit(f'--must: {k} is not in the bank')
    for k in a.must_not or ():
        if k in {f"{f['id']}#{f['sample']}" for f in forks}:
            raise SystemExit(f'--must-not: {k} is in the bank')
    Path(a.bank).write_text(''.join(json.dumps(f, ensure_ascii=False) + '\n' for f in forks), encoding='utf-8')
    s = bank_summary(forks, why, not_banked)
    if a.out:
        Path(a.out).write_text(json.dumps(dict(plan='modules master plan PY4d, the fork test at the end of turn: the bank',
                                               script='scripts/pc/py4d_fork.py bank', records=[str(d) for d in a.arm_dirs], **s),
                                          indent=1) + '\n', encoding='utf-8')
    print(json.dumps({k: v for k, v in s.items() if k != 'ids'}, indent=1))


# ---- run ----------------------------------------------------------------------------------------------------------------------------

def smoke_module(tree):
    """The frozen tree's scripts/colab/smoke_l4.py, loaded as a module."""
    import importlib.util
    spec = importlib.util.spec_from_file_location('smoke_l4_frozen', str(Path(tree) / 'scripts' / 'colab' / 'smoke_l4.py'))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def check_identity(arm, args):
    """The parsed flags are the arm's own: --code-check always; --code-return on the py4d arms, --code-ban on the PY4e ban arms
    and their references, --code-ban-read (never with --code-ban) on py4fal, py4fta and their references, the answer acts on py4eal,
    py4fal, py4fta and their references only, --turn-anchor on py4fta and its reference only."""
    want_return = arm in ('py4d', 'py4de', 'py4de-ref')
    want_ban = arm in ('py4e', 'py4de', 'py4e-ref', 'py4de-ref', 'py4eal', 'py4eal-ref')
    want_read = arm in READ_ARMS
    want_acts = arm in ('py4eal', 'py4eal-ref') + READ_ARMS
    if (bool(args.code_return) != want_return or bool(getattr(args, 'code_ban', False)) != want_ban or not args.code_check
            or bool(getattr(args, 'code_ban_read', False)) != want_read
            or bool(getattr(args, 'answer_close', False)) != want_acts
            or bool(getattr(args, 'turn_anchor', False)) != (arm in ANCHOR_ARMS)):
        raise SystemExit(f'{ARM_SETS.get(arm, arm)} is not the arm {arm}')


def arm_args(tree, arm, model, server, out, channel_port, live, samples):
    """tir4b's own parse of the arm's flags (smoke_l4 of the frozen tree), and the flags themselves."""
    from tools.igc import tir4b as T
    m = smoke_module(tree)
    if not hasattr(m, ARM_SETS[arm]):
        raise SystemExit(f'the tree {tree} has no smoke_l4.{ARM_SETS[arm]} (the arm {arm} needs a tree frozen after it)')
    flags = getattr(m, ARM_SETS[arm]).split()
    base = ['run', '--model', str(model), '--server', str(server), '--rows', 'bank', '--out', str(out), '--samples', str(samples),
            '--seed', '1', '--live', str(live), '--channel-port', str(channel_port)]
    args = T.parser().parse_args(base + flags)
    plain = vars(T.parser().parse_args(base))
    differ = {k for k, v in vars(args).items() if plain.get(k) != v}
    if differ - KNOWN:
        raise SystemExit(f'{ARM_SETS[arm]} sets {sorted(differ - KNOWN)}: not carried by this runner')
    check_identity(arm, args)
    return args, flags, sorted(differ)


def make_arm(args):
    from tools.igc import tir4b as T
    return T.Arm(trust=args.trust_line, inline_style=args.inline_style, channel=args.channel, code_check=args.code_check,
                 code_return=args.code_return,
                 # only when set: a frozen tree from before PY4e has no such argument, and its arms never set it
                 **(dict(code_ban=True) if getattr(args, 'code_ban', False) else {}),
                 **(dict(code_ban_read=True) if getattr(args, 'code_ban_read', False) else {}),   # PY4f, as code_ban
                 **(dict(turn_anchor=True) if getattr(args, 'turn_anchor', False) else {}),   # PY4f-tc, as code_ban: off by default
                 # MIP-Antiloop's acts (py4eal), as tir4b.run gives them to its Arm
                 **{k: getattr(args, k) for k in ANSWER_ACTS})


def latch_seeded():
    """Harness instrumentation: the reader of a fork whose thinking had an applied (a) act starts latched, as the live reader was at
    `</think>` (one check act), so a return re-arms it as live (CodeCheck.reopened). Patched on the module stream_service calls."""
    from tools.igc import code_check as CC
    if getattr(CC.for_rollout, '_py4d_fork', False):
        return
    orig = CC.for_rollout

    def for_rollout(rollout, *a, **kw):
        det = orig(rollout, *a, **kw)
        if getattr(rollout, '_prefix_acted', False) and det.check:
            det.acted = True
            det.check_acts = 1
            det.reader_counts['fork: latched as at </think> (an (a) act in the thinking)'] += 1
        return det
    for_rollout._py4d_fork = True
    CC.for_rollout = for_rollout


# ---- the ban trace (PB-46 (i)) ----------------------------------------------------------------------------------------------------
# One LANTA answer after `</think>` ran at 154-231 ms a token alone, and its `ban_step_ms` went with its record when the job was stopped
# (exit 143). The trace keeps, per channel ask, the ban step's time by part and the wall time between asks in a file of its own
# (<arm folder>/ban-trace.jsonl), flushed as it goes, so the token time splits into service time against everything else (shim,
# server, decode on the card) even for an answer that never finishes. Harness instrumentation: it reads what the step already
# computed (the ban's own slot_of call, its answer, the decode's input) and feeds nothing back. Counts, times and fixed codes only.
BAN_TRACE_ENV = 'MIP_BAN_TRACE'   # '1': on (the LANTA sbatch files set it); anything else: off
BAN_TRACE_FILE = 'ban-trace.jsonl'
# Flushed every BAN_TRACE_EVERY lines or BAN_TRACE_SECONDS since the last flush, whichever first; a SIGKILL or a SIGTERM the runner
# does not catch loses at most the lines since. Source: what a stop may lose. At the normal 18-26 ms a token (PB-46 (i), job 6810313)
# with --live 4, 64 lines are about 0.3-0.4 s of asks; in the slow mode (154-231 ms a token, one answer) the 2 s bound rules, about
# 10 lines. A flush is an append and a close (tens of microseconds), against a ban step of milliseconds.
BAN_TRACE_EVERY = 64
BAN_TRACE_SECONDS = 2.0
# the ban's answer (CodeBanRead.ban / CodeBan.ban's `why`) as a fixed code, never its text
BAN_WHY_CODES = {None: 'ban', 'not armed': 'unordered', 'no value proved false': 'no_false', 'no answer slot open': 'no_slot',
                 'the slot is off': 'off', 'a value proved false is written whole': 'whole', 'no token carries': 'no_token',
                 '': 'other', '-': 'not_asked'}


# PB-46 (p): per value walked, a short hash of the key code_check.BanCache would use, so a trace from a tree without the cache (the
# frozen 5317b1b) tells offline the share of lookups the cache would serve (scripts/pc/ban_cache_hits.py). The key is BanCache's own:
# (id of the pieces list, slot kind, slot text, recursion headroom, (type, repr) of the value, (type, repr) of the box value); the hash
# is sha1 of its repr, the first 12 hex characters (48 bits: a collision among the ~10^5 keys of one answer is ~10^-5 likely). Hashes
# only: no slot text and no value is written. BAN_TRACE_KEYS False writes None in those fields (the cost bench's off arm).
# The hash is salted (developer rule: a plain hash of a value can be searched, and the key holds the value proved false and the box
# value): sha1(salt + repr(key)) with a random per-process salt, os.urandom(16) once per process, never written anywhere (not to the
# trace, a log or a file). Equality of two hashes means equal keys only inside one process; ban_cache_hits.py counts hits inside one
# answer, and one answer is one process (a rerun of a dead attempt is another process and another attempt folder, so another trace
# file, but the file is opened in append mode, so a rerun into the same folder would share it: every trace line therefore also
# carries `ru`, a random per-process run id, not derived from the salt or from anything, and the reader groups by (answer, ru)).
BAN_TRACE_KEYS = True
KEY_HEX = 12
_KEY_SALT = os.urandom(16)
RUN_ID = os.urandom(6).hex()


def key_hash(key, salt=None):
    """The trace's hash of one BanCache key (a 6-tuple): sha1 of salt + repr(key), KEY_HEX hex characters; the salt is this process's
    random one (`salt` for the tests)."""
    return hashlib.sha1((_KEY_SALT if salt is None else salt) + repr(key).encode('utf-8', 'backslashreplace')).hexdigest()[:KEY_HEX]


def _vkey(v):
    """code_check._vkey (on main since PB-46 (o)), copied: the frozen tree has none. A value by its type and repr."""
    return type(v).__name__, repr(v)


def ban_trace_on(env=None):
    return (os.environ if env is None else env).get(BAN_TRACE_ENV) == '1'


def _why_code(why):
    if why is None:
        return 'ban'
    for prefix, code in BAN_WHY_CODES.items():
        if prefix and prefix != '-' and str(why).startswith(prefix):
            return code
    return 'other'


class BanTrace:
    """The trace file of one arm: lines buffered and appended every `every` lines or `seconds` (clock injectable for the tests);
    close() appends the rest. Thread-safe (the answers' asks come on the service's threads)."""

    def __init__(self, path, every=BAN_TRACE_EVERY, seconds=BAN_TRACE_SECONDS, clock=time.monotonic):
        import threading
        self.path, self.every, self.seconds, self.clock = Path(path), every, seconds, clock
        self.buf, self.lock, self.last = [], threading.Lock(), clock()

    def write(self, line):
        with self.lock:
            self.buf.append(json.dumps(line, separators=(',', ':')))
            if len(self.buf) >= self.every or self.clock() - self.last >= self.seconds:
                self._flush()

    def _flush(self):
        if self.buf:
            with open(self.path, 'a', encoding='utf-8') as f:
                f.write('\n'.join(self.buf) + '\n')
            self.buf = []
        self.last = self.clock()

    def close(self):
        with self.lock:
            self._flush()


# PB-46 (p): the token ids of the answers in flight when the runner is stopped by SIGTERM (tir4b writes ids.jsonl only for finished
# answers, so the slow answers of LANTA job 6810794, tr2-r04, which were stopped, left no ids). Token ids only, never decoded text; the
# name is not `inflight.jsonl` (another file of the harness's). One JSON line per answer that began and did not finish: id, sample,
# prompt_ids, out_ids (the ids taken, then the ids of the request the service had last seen, when no take came after it), taken,
# in_request. Written only with the trace on (MIP_BAN_TRACE=1), by the SIGTERM handler cmd_run installs.
INFLIGHT_IDS_FILE = 'inflight-ids.jsonl'


def dump_inflight(out, rollouts, tracer):
    """Flush the trace (its lock taken with a timeout: the handler runs between two bytecodes of the main thread, while a service
    thread may hold it), then write <out>/inflight-ids.jsonl atomically. Returns the number of answers written."""
    from tools.igc import run_writer
    if tracer is not None:
        got = tracer.lock.acquire(timeout=2.0)
        try:
            tracer._flush()
        finally:
            if got:
                tracer.lock.release()
    lines = []
    for r in rollouts:
        if not getattr(r, '_begun', False) or r.finish:
            continue
        ids = [int(t) for t in r.out]
        try:   # the request's tail (the service's own snapshot list of ids); a failure here still writes the ids taken
            tail = r.__dict__.get('_trace_req')
            extra = [int(t) for t in tail[1][:tail[2]]] if tail is not None and tail[0] == len(ids) else []
        except Exception:
            extra = []
        lines.append(json.dumps(dict(id=r.row['id'], sample=r.sample, prompt_ids=[int(t) for t in r.prompt], out_ids=ids + extra, taken=len(ids),
                                     in_request=len(extra))) + '\n')
    run_writer.write_atomic(Path(out) / INFLIGHT_IDS_FILE, ''.join(lines))
    return len(lines)


def term_dump_handler(out, rollouts, tracer, kill=os.kill, set_signal=None):
    """cmd_run's SIGTERM handler with the trace on: a second TERM ignored while it writes, dump_inflight, then the default action
    restored and TERM sent again, so the runner still ends by the signal (exit 143, as without the handler: no close(), no last save,
    the attempt judged by py4f_fork.sh as before)."""
    import signal
    set_signal = set_signal or signal.signal

    def handler(signum, frame):
        set_signal(signal.SIGTERM, signal.SIG_IGN)
        try:
            dump_inflight(out, rollouts, tracer)
        finally:
            set_signal(signal.SIGTERM, signal.SIG_DFL)
            kill(os.getpid(), signal.SIGTERM)
    return handler


_TRACE = None   # threading.local, made by install_ban_trace


def _trace_acc():
    """The accumulator of the ban step running on this thread, or None (outside a traced step the wrappers count nothing)."""
    return getattr(_TRACE, 'acc', None) if _TRACE is not None else None


def install_ban_trace(CC, tok):
    """Wrap, once per object, code_check.slot_of, CodeBan.ban / CodeBanRead.ban and tok.decode: each call inside a traced step adds its
    time to that step's accumulator; slot_of called inside ban() gives the slot's kind, length and trailing whitespace run (the
    ban's own reading, so no new reading is made), ban() its answer's code, its id count and whether it took the candidate walk. The
    wrapped functions return what they returned."""
    global _TRACE
    import threading
    if _TRACE is None:
        _TRACE = threading.local()
    pc = time.perf_counter
    if not getattr(CC.slot_of, '_ban_trace', False):
        orig_slot = CC.slot_of

        def slot_of(reply_text):
            acc = _trace_acc()
            if acc is None:
                return orig_slot(reply_text)
            t0 = pc()
            got = orig_slot(reply_text)
            acc['slot_ms'] += (pc() - t0) * 1e3
            acc['slot_n'] += 1
            if acc['in_ban'] and acc['sk'] is None and got is not None:
                s = got[1]
                acc['sk'], acc['sl'], acc['ws'] = got[0], len(s), len(s) - len(s.rstrip())
            return got
        slot_of._ban_trace = True
        slot_of.__wrapped__ = orig_slot
        CC.slot_of = slot_of
    for cls in {CC.CodeBan, getattr(CC, 'CodeBanRead', CC.CodeBan)}:
        if getattr(cls.__dict__.get('ban'), '_ban_trace', False) or 'ban' not in cls.__dict__:
            continue
        orig_ban = cls.__dict__['ban']

        def ban(self, reply_text, _orig=orig_ban):
            acc = _trace_acc()
            if acc is None:
                return _orig(self, reply_text)
            had = self.__dict__.get('_walked', '-')
            self.__dict__['_walked'] = None
            acc['in_ban'] = True
            acc['cb'] = self
            k0 = len(acc['kt'])
            t0 = pc()
            try:
                got = _orig(self, reply_text)
            finally:
                t1 = pc()
                acc['ban_ms'] += (t1 - t0) * 1e3
                acc['in_ban'] = False
                kt = acc['kt'][k0:]   # PB-46 (p): each value's walk, from its key to the next one's (the last to the ban's end)
                acc['kms'] += [round((b - a) * 1e3, 3) for a, b in zip(kt, kt[1:] + [t1])]
                walked = self.__dict__.get('_walked')
                if walked is None:   # not set by this call (a memo hit or an early answer): put back what was there
                    if had == '-':
                        self.__dict__.pop('_walked', None)
                    else:
                        self.__dict__['_walked'] = had
            acc['why'], acc['ids'], acc['walked'] = _why_code(got[2]), len(got[0]), walked
            acc['nf'] = len(self.false_v) if hasattr(self, 'false_v') else len(getattr(self, 'false', None) or ())
            return got
        ban._ban_trace = True
        ban.__wrapped__ = orig_ban
        setattr(cls, 'ban', ban)
    # PB-46 (p): the key BanCache would use, per value walked. On a tree with the cache, from the key BanCache.get receives (every value
    # 'on' the slot and not written whole, hit or miss); on a tree without it (or a ban with no cache attached), from the walk's own
    # `_resume(('false', n), F, kind, s)` call, made once per value walked just before its walk (`_ban_slot`), the headroom read from
    # `_ban_slot`'s own `limit` (the caller's frame): no new reading, nothing computed by the ban, no frame added under the walk.
    if hasattr(CC, 'CodeBanRead') and '_resume' in CC.CodeBanRead.__dict__ \
            and not getattr(CC.CodeBanRead.__dict__['_resume'], '_ban_trace', False):
        orig_res = CC.CodeBanRead.__dict__['_resume']

        def _resume(self, key, V, kind, s, _orig=orig_res):
            acc = _trace_acc()
            if acc is not None and acc['in_ban'] and BAN_TRACE_KEYS and key[0] == 'false' and self.__dict__.get('ban_cache') is None:
                limit = sys._getframe(1).f_locals.get('limit')
                acc['kh'].append(key_hash((id(self.pieces), kind, s, limit, _vkey(V), _vkey(self.box_v))))
                acc['kt'].append(pc())
            return _orig(self, key, V, kind, s)
        _resume._ban_trace = True
        _resume.__wrapped__ = orig_res
        CC.CodeBanRead._resume = _resume
    if hasattr(CC, 'BanCache') and not getattr(CC.BanCache.__dict__.get('get'), '_ban_trace', False):
        orig_get = CC.BanCache.__dict__['get']

        def get(cache, key, _orig=orig_get):
            acc = _trace_acc()
            if acc is not None and acc['in_ban'] and BAN_TRACE_KEYS:
                acc['kh'].append(key_hash(key))
                acc['kt'].append(pc())
            return _orig(cache, key)
        get._ban_trace = True
        get.__wrapped__ = orig_get
        CC.BanCache.get = get
    if not getattr(tok.__dict__.get('decode'), '_ban_trace', False):
        orig_dec = tok.decode

        def decode(x, *a, **kw):
            acc = _trace_acc()
            if acc is None or acc['in_rt']:
                return orig_dec(x, *a, **kw)
            t0 = pc()
            got = orig_dec(x, *a, **kw)
            acc['dec_ms'] += (pc() - t0) * 1e3
            acc['dec_n'] += 1
            if acc['phase'] == 'tir4b' and hasattr(x, '__len__'):
                acc['rl'] = max(acc['rl'] or 0, len(x))
            return got
        decode._ban_trace = True
        decode.__wrapped__ = orig_dec
        tok.decode = decode


def _new_acc():
    return dict(phase='tir4b', in_ban=False, in_rt=False, tir4b_ms=0.0, slot_ms=0.0, slot_n=0, ban_ms=0.0, dec_ms=0.0, dec_n=0, rl=None, sk=None,
                sl=None, ws=None, why='not_asked', ids=0, walked=None, nf=None, cb=None, kh=[], kt=[], kms=[])


def fork_rollout_class(cadence=False):
    """The fork's Rollout class; `cadence`: the reference of a ban arm (CadenceRollout)."""
    from tools.igc import tir4b as T

    class ForkRollout(T.Rollout):
        """A Rollout that keeps each reply a return cuts, its text and its token ids (instrumentation; the return is tir4b's).
        On a ban arm and its reference, two harness counters, neither fed back into a request: `ban_step_ms`, the time of each
        armed step's ban (tir4b's code_ban_step, the CodeBan or CodeBanRead state read included), and on --code-ban-read
        `ban_read_unknown`, each step where the open slot is 'unknown' (code_check.reach) on a value proved false, so that value
        brought no ban there (its place, its reply, how many values). None where the arm carries no such ban."""
        def __init__(self, *a, **kw):
            super().__init__(*a, **kw)
            self.cut_replies, self.reply_ids, self.shadow_bans = [], [], []
            ban = getattr(self.arm, 'code_ban', False) or getattr(self.arm, 'code_ban_read', False)
            self.ban_step_ms = [] if ban else None
            self.ban_read_unknown = [] if getattr(self.arm, 'code_ban_read', False) else None
            self.runaway_cap, self.runaway, self._since_act, self.wall = None, None, 0, None

        def done(self, finish):
            # the answer's wall-clock start and end (harness, not MIP): py4f_dead.py places the server log's lines against them, so a
            # line is attributed to the answers in flight at it (records hold 'seconds' only, A5's note); time.time() at the end, the
            # start from the monotonic 'started' drive_http set
            super().done(finish)
            now, mono = time.time(), time.monotonic()
            self.wall = dict(start=round(now - (mono - self.started), 3), end=round(now, 3))

        def take(self, new):
            if self.runaway_cap is None:
                return super().take(new)
            acts = sum(e.get('kind') in RUNAWAY_ACTS for e in self.events)
            got = super().take(new)
            # tokens written since the last act: reset when an act lands in this request (a rewind shortens out, so out's length is
            # not the count)
            self._since_act = 0 if sum(e.get('kind') in RUNAWAY_ACTS for e in self.events) > acts else self._since_act + len(new)
            return got

        def request(self):
            if not getattr(self, '_begun', False):   # the answer begins (drive_http's first request): its key on disk (fork_begun)
                self._begun = True
                hook = getattr(self, 'on_begin', None)
                if hook is not None:
                    hook(self)
            if self.runaway_cap is not None and not self.finish and self._since_act >= self.runaway_cap:
                acts = [e for e in self.events if e.get('kind') in RUNAWAY_ACTS]
                self.runaway = dict(at=len(self.out), since_last_act=self._since_act, cap=self.runaway_cap,
                                    last_act=dict(kind=acts[-1]['kind'], at=acts[-1].get('at')) if acts else None)
                self.done(RUNAWAY_FINISH)
                return None
            return super().request()

        def code_ban_step(self):
            t0 = time.perf_counter()
            ids = super().code_ban_step()
            ms = (time.perf_counter() - t0) * 1000.0
            cb = self.code_ban_state() if self.phase == 'answer' else None   # cached by its key: no new read, no new count
            if cb is None:
                return ids
            self.ban_step_ms.append(round(ms, 3))
            if self.ban_read_unknown is not None and getattr(cb, 'false_v', None):
                from tools.igc import code_check as CC
                slot = CC.slot_of(self.tok.decode(self.out[self.answer_start():]))
                if slot is not None:
                    n = sum(CC.reach(slot[1], v, slot[0])[0] == 'unknown' for v in cb.false_v)
                    if n:
                        self.ban_read_unknown.append(dict(at=len(self.out), reply=getattr(self, 'code_returns', 0), values=n))
            return ids

        def channel_code_ban_step(self, reply_tokens, req_tokens, base=None):
            tr = self.__dict__.get('_ban_trace')
            if tr is None or _TRACE is None:
                return self._channel_code_ban_step(reply_tokens, req_tokens, base)
            # the trace (PB-46 (i)): this step's parts in a thread-local accumulator, then one line; nothing fed back
            w0, c0 = time.perf_counter(), time.thread_time()
            self._trace_req = (len(self.out), req_tokens, len(req_tokens))   # the ids the service has seen (dump_inflight on TERM)
            acc = _TRACE.acc = _new_acc()
            self._trace_acc_now = acc
            try:
                armed, ids = self._channel_code_ban_step(reply_tokens, req_tokens, base)
            finally:
                _TRACE.acc = None
                self._trace_acc_now = None
            w1 = time.perf_counter()
            prev = self.__dict__.get('_trace_prev')
            at = len(self.out) + len(req_tokens)
            cb, rb = acc['cb'], None
            if cb is not None:   # PB-46 (p): the rebuild index, which ban object of this answer (a new one at each rebuild)
                if cb is not self.__dict__.get('_trace_cb'):
                    self._trace_cb, self._trace_nrb = cb, self.__dict__.get('_trace_nrb', -1) + 1
                rb = self._trace_nrb
            tr.write(dict(
                k=f"{self.row['id']}#{self.sample}", i=self.__dict__.get('_trace_i', 0), cells=len(self.prompt) + at, at=at,
                armed=bool(armed), ids=len(ids), why=acc['why'], walked=acc['walked'], nf=acc['nf'], sk=acc['sk'], sl=acc['sl'],
                ws=acc['ws'], rl=acc['rl'], whole_ms=round((w1 - w0) * 1e3, 3), tir4b_ms=round(acc['tir4b_ms'], 3),
                ban_ms=round(acc['ban_ms'], 3), slot_ms=round(acc['slot_ms'], 3), slot_n=acc['slot_n'], dec_ms=round(acc['dec_ms'], 3),
                dec_n=acc['dec_n'], cpu_ms=round((time.thread_time() - c0) * 1e3, 3),
                dt_ms=None if prev is None else round((w0 - prev[0]) * 1e3, 3),
                gap_ms=None if prev is None else round((w0 - prev[1]) * 1e3, 3), t=round(time.time(), 3),
                ru=RUN_ID, rb=rb, von=None if cb is None else len(acc['kh']), kh=acc['kh'] or None, kms=acc['kms'] or None))
            self._trace_i = self.__dict__.get('_trace_i', 0) + 1
            self._trace_prev = (w0, time.perf_counter())
            return armed, ids

        if hasattr(T.Rollout, 'reply_text'):   # a tree with tir4b.ReplyText: its decode timed whole, the reply's length noted
            def reply_text(self, ids):
                acc = _trace_acc()
                if acc is None:
                    return super().reply_text(ids)
                acc['in_rt'] = True
                t0 = time.perf_counter()
                try:
                    return super().reply_text(ids)
                finally:
                    acc['in_rt'] = False
                    acc['dec_ms'] += (time.perf_counter() - t0) * 1e3
                    acc['dec_n'] += 1
                    if acc['phase'] == 'tir4b':
                        acc['rl'] = max(acc['rl'] or 0, len(ids))

        def _tir4b_step(self, reply_tokens, req_tokens, base):
            acc = self.__dict__.get('_trace_acc_now')
            if acc is None:
                return super().channel_code_ban_step(reply_tokens, req_tokens, base=base)
            t0 = time.perf_counter()
            try:
                return super().channel_code_ban_step(reply_tokens, req_tokens, base=base)
            finally:
                acc['tir4b_ms'] = (time.perf_counter() - t0) * 1e3
                acc['phase'] = 'counter'

        def _channel_code_ban_step(self, reply_tokens, req_tokens, base=None):
            t0 = time.perf_counter()
            armed, ids = self._tir4b_step(reply_tokens, req_tokens, base)
            ms = (time.perf_counter() - t0) * 1000.0
            if not armed:
                return armed, ids
            self.ban_step_ms.append(round(ms, 3))
            cb = getattr(self, '_code_ban', None)
            if self.ban_read_unknown is not None and cb is not None and getattr(cb, 'false_v', None):
                from tools.igc import code_check as CC
                reply_ids = (self.out[self.answer_start():] + list(reply_tokens)) if self.phase == 'answer' else list(reply_tokens)
                slot = CC.slot_of(self._counter_text(reply_ids))
                if slot is not None:
                    n = sum(CC.reach(slot[1], v, slot[0])[0] == 'unknown' for v in cb.false_v)
                    if n:
                        self.ban_read_unknown.append(dict(at=len(self.out) + len(req_tokens), reply=getattr(self, 'code_returns', 0), values=n))
            return armed, ids

        def _counter_text(self, reply_ids):
            """tok.decode(reply_ids) for the counter above, the last step's text reused (tir4b.ReplyText, PB-46 (i)): its own cache, since
            its reply starts at answer_start() while the ban step's starts at a mark inside the request when there is one (one cache
            for both lists would decode whole at every step there). A tree with no ReplyText decodes whole, as before."""
            cache = self.__dict__.get('_counter_cache')
            if cache is None:
                cls = getattr(T, 'ReplyText', None)
                if cls is None:
                    return self.tok.decode(reply_ids)
                cache = self._counter_cache = cls(self.tok)
            return cache.decode(reply_ids)

        def return_false_code(self):
            before = self.text()
            ids = list(self.out[self.answer_start():])
            sent = super().return_false_code()
            if sent:
                self.cut_replies.append('</think>' + before.rsplit('</think>', 1)[1])
                self.reply_ids.append(ids)
            return sent
    if not cadence:
        return ForkRollout

    class CadenceRollout(ForkRollout):
        """The reference at the ban's cadence: the ban arm's own code path (arm.code_ban, so code_ban_state arms it and request()
        goes one token a request exactly where the ban arm does, with the same seeds), the ban's ids computed and withheld: bias()
        carries none of them and take() writes no `code ban` event. Each step that would have carried the ban is kept apart
        (shadow_bans: where, which reply, how many ids, whether the reference's own token was one of them; counts only)."""
        def code_ban_step(self):
            super().code_ban_step()
            self._withheld, self.code_ban_pending = self.code_ban_pending, None
            return set()

        def bias(self):
            # the ban arm declines a ban that would take its bias past BIAS_MAX (tir4b.Rollout.bias: no event); the withheld step
            # there is dropped too, so the reference records a step exactly where the ban arm carries one
            b = super().bias()
            w = getattr(self, '_withheld', None)
            if w is not None and len(b or {}) + len(w['ids']) > T.BIAS_MAX:
                self._withheld = None
            return b

        def channel_code_ban_step(self, reply_tokens, req_tokens, base=None):
            armed, _ = super().channel_code_ban_step(reply_tokens, req_tokens, base=base)
            self._channel_withheld, self._channel_ban_pending = getattr(self, '_channel_ban_pending', None), None
            return armed, set()

        def channel_code_ban_taken(self, tid):
            p, self._channel_withheld = getattr(self, '_channel_withheld', None), None
            if p is not None:
                chosen = int(tid)
                self.shadow_bans.append(dict(kind=SHADOW_KIND, at=p['at'], reply=getattr(self, 'code_returns', 0),
                                             ids=len(p['ids']), spellings=len(p['targets']), chosen_in_ban=chosen in p['ids']))

        def take(self, new):
            p, self._withheld = getattr(self, '_withheld', None), None
            if p is not None:
                chosen = int(new[0]) if new else None
                self.shadow_bans.append(dict(kind=SHADOW_KIND, at=len(self.out), reply=getattr(self, 'code_returns', 0),
                                             ids=len(p['ids']), spellings=len(p['targets']), chosen_in_ban=chosen in p['ids']))
            return super().take(new)
    return CadenceRollout


def seed_step_backs(rows, work):
    """--code-ban arms on a bank built before `prefix_step_backs` (2026-12-04): each row's step backs read from its original record
    (`work`/<chunk>/py4a/records.json, the bank's chunk, id and sample). A row with neither stops the run (the ban would miss them)."""
    missing = [r for r in rows if 'prefix_step_backs' not in r]
    if not missing:
        return rows
    if not work:
        raise SystemExit(f'{len(missing)} bank rows carry no prefix_step_backs: give --work (the folder of the original records)')
    cache = {}
    for r in missing:
        p = Path(work) / r['chunk'] / 'py4a' / 'records.json'
        if p not in cache:
            cache[p] = {(x['id'], int(x.get('sample', 0))): x for x in json.loads(p.read_text(encoding='utf-8'))}
        r['prefix_step_backs'] = step_backs(cache[p][(r['id'], int(r['sample']))])
    return rows


def build_fork(row, sample, seed, arm, ids, tok, cls):
    r = cls(row, sample, list(row['prompt_ids']), arm, ids, tok, seed, thinking=True)
    prefix = list(row['prefix_ids'])
    if not prefix or prefix[-1] != ids.think_close:
        raise ValueError(f"{row['id']}#{row['sample']}: the prefix does not end at </think>")
    n = len(prefix)
    r.out = prefix
    r.spans = [list(sp) for sp in row.get('prefix_spans') or [] if sp[1] <= n]
    r.thought = r.quote_scan = r.checked = r.factor_scan = n
    r.phase = 'answer'
    r.loop_floor = n
    r._prefix_acted = bool(row.get('prefix_acted'))
    r.code_ban_seed = list(row.get('prefix_step_backs') or ())   # --code-ban (PY4e): the step backs before the cut, as events
    r._fork_prefix_len = n
    r._fork_row = row
    return r


# ---- the cut at the act (PY4f-tc stage A, 2026-12-11) -------------------------------------------------------------------------------
# A fork row of kind CUT_KIND is one stored answer cut just before the anchored fire, not at its `</think>`: the bank row's prefix (the
# thinking through the turn's `</think>`), then the stored reply up to the cut (`cut_reply_ids`, which holds the marks the model wrote in
# its reply), then the stored request that ends at the fire (`fire_ids`), taken on CPU through Rollout.take() as one request so the act
# is the Rollout's own and lands on the stored text for every seed; the engine generates only what follows the act. Built by
# scripts/pc/py4f_cut.py bank. The state at the cut is the stored (off) arm's: its spent rewinds (`cut_rewinds`, reseed as
# rewind_answer sets it), the ban's step backs (prefix_step_backs; the ban state is rebuilt from the text and them, as code_ban_state
# reads it), the reader latch (prefix_acted), phase `answer` with the turn's start where the phase became `answer`.
CUT_KIND = 'cut_at_act'
CUT_SAMPLE_BASE = 100   # a cut answer's sample is CUT_SAMPLE_BASE + n (its seed seed_of(1, id, n)): no key of the stored run is reused


def build_cut(row, sample, seed, arm, ids, tok, cls):
    """A Rollout at the cut. The phase becomes `answer` with the text ending at the turn's `</think>` (build_fork), and only then is the
    stored reply up to the cut appended: set the other way round (the whole prefix, then the phase), the phase setter would keep the
    last mark of the reply as the turn's start and --turn-anchor would do nothing (check_cut_anchor raises on it)."""
    from tools.igc import tir4b as T
    r = build_fork(row, sample, seed, arm, ids, tok, cls)
    turn = len(row['prefix_ids'])
    r.out = r.out + list(row['cut_reply_ids'])
    r.rewinds = int(row.get('cut_rewinds') or 0)
    r.reseed = 7919 * r.rewinds   # as rewind_answer leaves it after that many rewinds
    r.checked = len(r.out)
    # line_back_due as the answer's own checks leave it at a request end at the cut (its base the window's start)
    r.line_back_mark = (r.answer_anchor(), (len(r.out) - r.answer_anchor()) // T.LINE_BACK_EVERY)
    check_cut_anchor(r, turn)
    r._cut = dict(turn_start=turn, cut_at=len(r.out), fire_at=len(r.out) + len(row.get('fire_ids') or ()), rewinds_at_cut=r.rewinds,
                  anchor_at_cut=r.answer_anchor(), answer_start_at_cut=r.answer_start(),
                  marks_in_reply_at_cut=r.out[turn:].count(ids.think_close), seed_n=sample - CUT_SAMPLE_BASE)
    return r


def check_cut_anchor(r, turn):
    """The turn's start after the cut prefix is loaded: the phase setter kept `turn` (the place after the turn's `</think>`); with
    --turn-anchor answer_anchor() is `turn` and, when the loaded reply holds a mark the model wrote, not answer_start(); with the flag
    off answer_anchor() is answer_start(). ValueError otherwise (the flag would silently do nothing)."""
    if getattr(r, '_turn_start', None) != turn:
        raise ValueError(f'turn start {getattr(r, "_turn_start", None)} after loading the cut, not {turn}')
    if getattr(r.arm, 'turn_anchor', False):
        if r.answer_anchor() != turn:
            raise ValueError(f'answer_anchor() {r.answer_anchor()} != the turn start {turn}')
        if r.ids.think_close in r.out[turn:] and r.answer_anchor() == r.answer_start():
            raise ValueError('answer_anchor() == answer_start() though the reply holds a mark')
    elif r.answer_anchor() != r.answer_start():
        raise ValueError('flag off: answer_anchor() != answer_start()')


def fire_cut(r):
    """Take the stored request that ends at the fire (CPU, through Rollout.take(), as the driver hands a request's tokens; the stream
    service is not open yet: its loop detectors count only in these arms, so nothing is lost). The answer acts it triggered, each with
    where its reads started, are kept in r._cut['fire_acts']; the continuation counts from after them."""
    row = r._fork_row
    fire = list(row.get('fire_ids') or ())
    before = len(r.events)
    if fire:
        r.take(fire)
    acts = [dict(kind=e['kind'], at=e['at'], cut_tokens=e.get('cut_tokens'), rewind=e.get('rewind'),
                 anchor=e.get('anchor'), answer_start=e.get('answer_start'), before_last_mark=e.get('before_last_mark'),
                 reads_held=e.get('reads_held')) for e in r.events[before:] if e['kind'] in ('answer rewind', 'answer close')]
    r._cut.update(fire_acts=acts, after_fire=len(r.out), finish_at_fire=r.finish)
    r._fork_prefix_len = len(r.out)
    return acts


def _sha(text):
    return hashlib.sha256((text or '').encode('utf-8')).hexdigest()[:16]


def fork_record(r, arm_name):
    from tools.igc.select_rows import right
    from tools.igc.suite_score import reply
    rec = r.record(right)
    row = r._fork_row
    first = r.cut_replies[0] if r.cut_replies else ('</think>' + rec['text'].rsplit('</think>', 1)[1] if '</think>' in rec['text'] else '')
    rec.update(orig_key=f"{row['id']}#{row['sample']}", fork_kind='code_reply', fork_arm=arm_name, fork_sample=row['sample'],
               fork_k=getattr(r, '_fork_k', None), fork_prefix_tokens=r._fork_prefix_len,
               continuation_tokens=len(r.out) - r._fork_prefix_len, orig_right=row.get('orig_right'), category=row.get('category'),
               prefix_acted=row.get('prefix_acted'), prefix_steer_done=row.get('prefix_steer_done'), returns=len(r.cut_replies),
               first_reply_sha=_sha(reply(first)),
               # the first reply's token ids (the cut r1, else the reply after the prefix): read-ban finds where two arms part
               first_reply_ids=list(r.reply_ids[0] if r.reply_ids else r.out[r._fork_prefix_len:]),
               shadow_bans=list(r.shadow_bans), reference=is_reference(arm_name),
               # harness counters (ForkRollout): None where the arm carries no such ban
               ban_step_ms=getattr(r, 'ban_step_ms', None), ban_read_unknown=getattr(r, 'ban_read_unknown', None))
    if getattr(r, '_cut', None) is not None:   # the cut at the act: where it was cut, the acts at the fire (CPU), the seed's n
        rec.update(fork_kind=CUT_KIND, cut=dict(r._cut))
    if getattr(r, 'wall', None) is not None:   # wall-clock start and end (py4f_dead.py's attribution of the server log's lines)
        rec['wall'] = dict(r.wall)
    if getattr(r, 'runaway', None) is not None:   # the runaway stop (RUNAWAY_TOKENS since the last act): finish `loop uncaught`
        rec['runaway'] = dict(r.runaway)
    return rec


def segments(rec):
    """Check acts of (a) per conclusion: the thinking before the fork (from the bank), then each return; and the returns."""
    from tools.igc import code_check as CC
    segs, n = [1 if rec.get('prefix_acted') else 0], 0
    for e in rec.get('events') or ():
        if e.get('kind') == 'code answer returned':
            segs.append(0)
            n += 1
        elif (e.get('kind') == CC.KIND and e.get('applied') and e.get('code_check') == 'check') or \
                (e.get('kind') == 'verified candidate close' and e.get('route') == CC.FORM):
            segs[-1] += 1
    return segs, n


def answer_keys(rows, samples):
    """Every answer key (id#sample) cmd_run builds from a bank: a fork row's samples row sample x samples + k, a cut row's
    CUT_SAMPLE_BASE + n for each n of its cut_samples."""
    out = []
    for row in rows:
        if row.get('fork_kind') == CUT_KIND:
            out += [f"{row['id']}#{CUT_SAMPLE_BASE + int(n)}" for n in row['cut_samples']]
        else:
            out += [f"{row['id']}#{int(row['sample']) * samples + k}" for k in range(samples)]
    return out


def read_keys(path):
    """The answer keys of a rerun (--keys FILE: a JSON list of id#sample, py4f_dead.py's rerun-keys-<arm>.json), or None."""
    if not path:
        return None
    keys = json.loads(Path(path).read_text(encoding='utf-8'))
    if not isinstance(keys, list) or not keys or not all(isinstance(k, str) and '#' in k for k in keys):
        raise SystemExit(f'--keys {path}: a non-empty JSON list of id#sample')
    return set(keys)


def fork_saver(out, rollouts, arm_name, began, record=None, clock=time.monotonic):
    """cmd_run's save (drive_http's on_round, called as each answer ends, and once at the end with last=True): the finished answers'
    fork records (<out>/records.json, the whole list) and their ids (<out>/ids.jsonl), each written atomically (run_writer.write_atomic:
    a taskkill inside a write leaves the file before it, never a truncated one), then the `N/M done` progress line. Written at EVERY
    finish (PB-44, advisor 2026-12-15): the 30 s window this save had (copied from tir4b's run save, 90b7a64, no reason recorded) left
    an answer that finished inside it with no record when the arm then stopped. Cost: the whole list is dumped again at each finish
    (a fork stage's few hundred answers, each finish seconds apart at --live 4). `record` (default fork_record) and `clock` are
    injectable for the tests."""
    from tools.igc import run_writer
    record = record or fork_record
    out = Path(out)
    written = [0]

    def save(last=False):
        done = [r for r in rollouts if r.finish]
        if len(done) == written[0] and not last:
            return
        records = [record(r, arm_name) for r in done]
        run_writer.write_atomic(out / 'records.json', json.dumps(records, ensure_ascii=False))
        run_writer.write_atomic(out / 'ids.jsonl', ''.join(
            json.dumps(dict(id=r.row['id'], sample=r.sample, prompt_ids=r.prompt, out_ids=r.out, spans=r.spans)) + '\n' for r in done))
        written[0] = len(done)   # after the files are written (tir4b's R15 order)
        print(f'{len(done)}/{len(rollouts)} done, {sum(x["right"] for x in records)} right, {round(clock() - began)} s', flush=True)
    return save


BEGUN_FILE = 'begun.json'   # <arm folder>/begun.json: the keys of the answers that began, in order (ids only)


def fork_begun(out):
    """The hook each fork rollout calls at its first request (ForkRollout.request): its key appended to <out>/begun.json, written
    atomically under a lock (the answers begin on drive_http's threads). py4f_dead.py reads it: an answer that began and has no record
    is the only one read_ban may score `length` after -r3 (advisor, 2026-12-15, item 2: an answer that never began is not scored)."""
    import threading
    from tools.igc import run_writer
    out, keys, lock = Path(out), [], threading.Lock()

    def begin(r):
        with lock:
            keys.append(f"{r.row['id']}#{r.sample}")
            run_writer.write_atomic(out / BEGUN_FILE, json.dumps(keys))
    return begin


def drive_saving(drive, save, close):
    """cmd_run's drive: `drive()` (drive_http with on_round=save), then, whatever happened, `close()` (the MIP service's stats and stop;
    its return is returned) and save(last=True) (PB-44: a drive that raises still leaves every finished answer on disk; close runs
    even if that save raises). A taskkill runs neither: the write at each finish (fork_saver) covers it."""
    stats = None
    try:
        drive()
    finally:
        try:
            stats = close()
        finally:
            save(last=True)
    return stats


def cmd_run(a):
    where = use_tree(a.tree)
    from transformers import AutoTokenizer, GenerationConfig
    from tools.igc import code_check as CC, fork_probe, tir4b as T
    rows = [json.loads(ln) for ln in Path(a.bank).read_text(encoding='utf-8').splitlines() if ln.strip()]
    args, flags, differ = arm_args(a.tree, a.arm, a.model, a.server, a.out, a.channel_port, a.live, a.samples)
    if ban_armed(args):   # PY4e and PY4f: the step backs before the cut, read by the ban
        seed_step_backs(rows, getattr(a, 'work', None))
    label = (f'{a.arm}: the reference of {[k for k, v in REFERENCE.items() if v == a.arm][0]} ({ARM_SETS[a.arm]} flags, the ban '
             'computed and withheld: py4a / py4d at the ban cadence, never plain)') if is_reference(a.arm) else a.arm
    plan = dict(arm=a.arm, label=label, flags=' '.join(flags), parsed_differ=differ, tree=str(Path(a.tree).resolve()), tir4b=str(where),
                bank=str(a.bank), forks=len(rows), questions=len({r['id'] for r in rows}), samples=a.samples,
                answers=sum(len(r['cut_samples']) if r.get('fork_kind') == CUT_KIND else a.samples for r in rows), live=a.live, server=a.server, channel_port=a.channel_port, out=str(a.out))
    keys = read_keys(getattr(a, 'keys', None))
    if keys is not None:   # a rerun of a dead attempt: only the answers it names (py4f_dead.py's rerun keys), never the rest
        unknown = sorted(keys - set(answer_keys(rows, a.samples)))
        if unknown:
            raise SystemExit(f'{len(unknown)} --keys are not answers of this bank: {unknown[:5]}')
        plan['answers'], plan['keys'] = len(keys), sorted(keys)
    trace = ban_trace_on() and ban_armed(args)   # PB-46 (i): the per-ask ban trace, MIP_BAN_TRACE=1 (the LANTA sbatch files)
    if trace:
        plan['ban_trace'] = dict(file=BAN_TRACE_FILE, every=BAN_TRACE_EVERY, seconds=BAN_TRACE_SECONDS)
    if a.dry:
        print('DRY', json.dumps(plan))
        return plan
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    tok = AutoTokenizer.from_pretrained(a.model)
    ids = T.Ids(tok, T.eos_ids(a.model, tok, GenerationConfig))
    if not ids.same_lines:
        raise SystemExit(f'line ends {sorted(ids.lines)} do not match expected {{198, 271}}')
    arm = make_arm(args)
    arm.code_box = {r['id']: r['box'] for r in rows}
    latch_seeded()
    cls = fork_rollout_class(cadence=is_reference(a.arm))
    rollouts = []
    for row in rows:
        if row.get('fork_kind') == CUT_KIND:   # the cut at the act: the seeds by sample index n, the stored request to the fire on CPU
            for k, n in enumerate(row['cut_samples']):
                r = build_cut(row, CUT_SAMPLE_BASE + int(n), T.seed_of(1, row['id'], int(n)), arm, ids, tok, cls)
                r._fork_k = k
                acts = fire_cut(r)
                if a.arm in ANCHOR_ARMS and not acts:
                    raise SystemExit(f"{row['id']} n={n}: no answer act at the fire with --turn-anchor (the cut is not at the act)")
                r.runaway_cap, r._since_act = RUNAWAY_TOKENS, 0   # the runaway stop counts from the act at the fire
                rollouts.append(r)
            continue
        for k in range(a.samples):
            n = int(row['sample']) * a.samples + k
            r = build_fork(row, n, T.seed_of(1, row['id'], n), arm, ids, tok, cls)
            r._fork_k = k
            rollouts.append(r)
    if keys is not None:
        rollouts = [r for r in rollouts if f"{r.row['id']}#{r.sample}" in keys]
    (out / 'arm.json').write_text(json.dumps(dict(plan, context=T.CONTEXT, sampling=T.SAMPLING, think_close=ids.think_close,
                                                  args=vars(args)), default=str), encoding='utf-8')
    service, extra = T.open_channel(args, tok, ids, key=lambda r: f"{r.row['id']}#{r.sample}")
    T.stream_service(args, service, ids, tok)
    tracer = None
    if trace:
        tracer = BanTrace(out / BAN_TRACE_FILE)
        install_ban_trace(CC, tok)
        for r in rollouts:
            r._ban_trace = tracer
        import signal
        if hasattr(signal, 'SIGTERM'):   # PB-46 (p): on SIGTERM the trace flushed and the in-flight answers' ids written, then exit 143
            signal.signal(signal.SIGTERM, term_dump_handler(out, rollouts, tracer))
    began = time.monotonic()
    save = fork_saver(out, rollouts, a.arm, began)
    begin = fork_begun(out)
    for r in rollouts:
        r.on_begin = begin

    def close():
        if tracer is not None:
            tracer.close()
        stats = service.stats()
        service.stop()
        return stats
    stats = drive_saving(lambda: T.drive_http(tree_post(T, a.server), tok, ids, rollouts, lambda: None, live_most=a.live,
                                              on_round=save, extra=extra), save, close)
    records = [fork_record(r, a.arm) for r in rollouts]
    from tools.igc.select_rows import right
    cut = []
    for r in rollouts:
        for j, text in enumerate(r.cut_replies):
            c = dict(id=r.row['id'], suite=r.row.get('suite'), answer=r.row['answer'], sample=f'{r.sample}r{j + 1}', text=text,
                     finish='returned', tokens=len(tok.encode(text, add_special_tokens=False)))
            c['right'] = right(r.row, text)
            cut.append(c)
    (out / 'cut').mkdir(exist_ok=True)
    (out / 'cut' / 'records.json').write_text(json.dumps(cut, ensure_ascii=False), encoding='utf-8')
    segs = [segments(x) for x in records]
    box = {row['id']: row['box'] for row in rows}
    report = dict(
        arm=a.arm, forks=len(rows), samples=a.samples, answers=len(records), right=sum(x['right'] for x in records),
        tokens=sum(x['tokens'] for x in records), continuation_tokens=sum(x['continuation_tokens'] for x in records),
        seconds=round(time.monotonic() - began, 1), finish=dict(Counter(x['finish'] for x in records)),
        returns=dict(Counter(n for _, n in segs)), cut_replies=len(cut),
        check_acts_per_conclusion=dict(Counter(max(s) for s, _ in segs)),
        answer_class=dict(Counter(x.get('answer_class') for x in records)),
        touches=CC.audit(records, box), channel=stats,
        withheld=dict(answers=sum(bool(x['shadow_bans']) for x in records), steps=sum(len(x['shadow_bans']) for x in records),
                      token_in_ban=sum(s['chosen_in_ban'] for x in records for s in x['shadow_bans'])),
        ban_read_unknown=unknown_summary(records), ban_step_ms=time_summary(records))
    (out / 'report.json').write_text(json.dumps(report, default=str), encoding='utf-8')
    print('REPORT', json.dumps({k: v for k, v in report.items() if k != 'channel'}, default=str), flush=True)
    return report


# ---- read ---------------------------------------------------------------------------------------------------------------------------

def _verdicts(d):
    p = Path(d) / 'verdicts.json'
    return json.loads(p.read_text(encoding='utf-8')) if p.exists() else {}


def _key(rec):
    return f"{rec['id']}#{rec['sample']}"


def sign_p(wins, losses):
    """One-sided sign test: P(X >= wins) for X ~ Bin(wins + losses, 1/2)."""
    from math import comb
    n = wins + losses
    return 1.0 if n == 0 else sum(comb(n, k) for k in range(wins, n + 1)) / 2 ** n


def fork_class(rec):
    """The class of a fork's answer (AGENTS.md "Three classes"): guided by software when a box value was steered and finished in the
    thinking, before the cut (the bank's prefix_steer_done: the fork record holds no event before the cut) or after it; else the
    model's own (a return line carries no value). Nothing here writes a final answer."""
    from tools.igc import code_check as CC
    steered = rec.get('prefix_steer_done') or any(e.get('kind') == 'steered value' and e.get('what') == CC.KIND and e.get('done')
                                                  for e in rec.get('events') or ())
    return 'guided_by_software' if steered else 'model_own'


def missing(recs_a, va, cut, vc, recs_d=(), vd=None):
    """Records with a reply (`</think>` and text after it: the API reader reads only those) and no verdict yet."""
    has = lambda x: '</think>' in (x.get('text') or '')   # noqa: E731
    return dict(py4a=sum(has(x) and _key(x) not in va for x in recs_a), py4d=sum(has(x) and _key(x) not in (vd or {}) for x in recs_d),
                cut=sum(_key(c) not in vc for c in cut))


def cmd_missing(a):
    """The count of records in one arm folder with a reply and no verdict (the launcher reruns the reader while it is not 0)."""
    recs = json.loads((Path(a.dir) / 'records.json').read_text(encoding='utf-8'))
    print(missing(recs, _verdicts(a.dir), [], {})['py4a'])


RETURNED = 'code answer returned'
REARMED = 're-armed: one check act after a return'


def _is_check_act(e):
    """The predicates of segments(): (a)'s applied step back, or its close on the form program output."""
    from tools.igc import code_check as CC
    if e.get('kind') == CC.KIND and e.get('applied') and e.get('code_check') == 'check':
        return 'step back'
    if e.get('kind') == 'verified candidate close' and e.get('route') == CC.FORM:
        return 'close'
    return None


def _stated_in(text, question):
    """The output values the frozen tree's own reader (code_check.stated) reads on the lines of `text`, outside fences, with the
    paragraph's last call as CodeCheck.line keeps it. Nothing is executed."""
    from tools.igc import code_check as CC
    prog = CC.program_of(question)
    if prog is None:
        return []
    words, examples = CC.slot_words(question), CC.example_outputs(question)
    fence, last, out = False, None, []
    for line in text.split('\n'):
        fenced = fence or line.lstrip().startswith('```')
        if line.count('```') % 2 == 1:
            fence = not fence
        before, calls = last, CC.calls_in(line)
        if calls:
            last = calls[-1][1]
        if not line.strip():
            last = None
        if fenced:
            continue
        value = CC.stated(line, prog[1], last_call=before, slot_words=words, examples=examples)[0]
        if value is not None:
            out.append(value)
    return out


def _next_reply(text, prev, box):
    """The value of a reply (`</think>` and the text after it) by the set's own scorer (code_check.returned_fact): the box value,
    the same false value as `prev` (the value the return sent back, the set's `==`), another false value, or no readable value."""
    from tools.igc import code_check as CC
    got = CC.returned_fact(text, box)
    if got.why == 'equal':
        return 'the box value'
    if got.stated is None:
        return 'no readable value' if got.why != 'no usable box value' else 'no usable box value'
    v = CC._value(got.stated)
    if v is CC.UNREAD:
        return 'no readable value'
    bv = CC.box_value(box)
    if bv is not CC.UNREAD and CC.cruxeval_equal(bv, v):
        return 'the box value'
    if prev is not CC.UNREAD and CC.cruxeval_equal(prev, v):
        return 'the same false value'
    return 'another false value'


def per_return(rec, cut, box, question):
    """One dict per return event of a py4d record: `stated` (the reopened thinking, from after the return line to the next return
    line or the last `</think>`: a check act on a stated output, else the frozen reader's read of an output, the box value or
    another, else none), `check_act` (the (a) act between this return and the next: close, step back, none), `next_reply` (the reply
    after it: cut reply r<j+2>, or the final reply; stuck when the answer did not close again). `cut`: cut records by id#sample."""
    from tools.igc import code_check as CC
    ev = list(rec.get('events') or ())
    at = [n for n, e in enumerate(ev) if e.get('kind') == RETURNED]
    if not at:
        return []
    text = rec.get('text') or ''
    key = _key(rec)
    # where each return line stands in the text, in order (the event's fact, as cut to 300 characters)
    pos, start = [], 0
    for n in at:
        fact = str(ev[n].get('fact') or '')
        p = text.find(fact, start) if fact else -1
        pos.append(p)
        if p >= 0:
            start = p + len(fact)
    close = text.rfind('</think>')
    bv = CC.box_value(box)
    out = []
    for j, n in enumerate(at):
        end_ev = at[j + 1] if j + 1 < len(at) else len(ev)
        acts = [a for a in (_is_check_act(e) for e in ev[n + 1:end_ev]) if a]
        # (a): the reopened thinking
        stated = 'none read'
        if acts:
            stated = 'acted on'
        elif pos[j] >= 0:
            s = text.find('\n', pos[j])
            s = len(text) if s < 0 else s
            e = pos[j + 1] if j + 1 < len(pos) and pos[j + 1] >= 0 else (close if close > s else len(text))
            vals = _stated_in(text[s:e], question)
            if vals:
                v = CC._value(vals[-1])
                stated = 'read: the box value' if bv is not CC.UNREAD and v is not CC.UNREAD and CC.cruxeval_equal(bv, v) \
                    else 'read: another value'
        else:
            stated = 'return line not found in the text'
        # (c): the value sent back is the reply this return cut (r<j+1>); the next reply is r<j+2> or the final one
        sent = cut.get(f'{key}r{j + 1}')
        prev = CC.UNREAD
        if sent is not None:
            g = CC.returned_fact(sent.get('text') or '', box)
            prev = CC._value(g.stated) if g.stated is not None else CC.UNREAD
        if prev is CC.UNREAD and ev[n].get('stated'):
            prev = CC._value(str(ev[n]['stated']))
        nxt = cut.get(f'{key}r{j + 2}')
        if nxt is not None:
            reply = _next_reply(nxt.get('text') or '', prev, box)
        elif j + 1 < len(at):
            reply = 'cut reply missing'
        elif rec.get('finish') != 'stop' or close < max(pos[j], 0):
            reply = 'stuck (no reply)'
        else:
            reply = _next_reply(text[close:], prev, box)
        out.append(dict(key=key, id=rec['id'], category=rec.get('category'), stated=stated,
                        check_act=acts[0] if acts else 'none', check_acts=len(acts), next_reply=reply))
    return out


def returns_read(recs, cut, box, question):
    """per_return over the py4d records, counted as returns with their distinct questions, in all and by the record's category
    (the bank's fork kind: reverted after a step back, never touched by (a), ...). Ids and counts only."""
    rows = [g for x in recs for g in per_return(x, cut, box.get(x['id']), question.get(x['id']) or '')]

    def agg(sel):
        def by(field):
            return {k: dict(returns=sum(g[field] == k for g in sel), questions=len({g['id'] for g in sel if g[field] == k}))
                    for k in sorted({g[field] for g in sel})}
        return dict(returns=len(sel), answers=len({g['key'] for g in sel}), questions=len({g['id'] for g in sel}),
                    stated=by('stated'), check_act=by('check_act'), next_reply=by('next_reply'),
                    more_than_one_act=sum(g['check_acts'] > 1 for g in sel))
    return dict(all=agg(rows), by_category={c: agg([g for g in rows if g['category'] == c]) for c in sorted({g['category'] or ''
                                                                                                             for g in rows})})


def rearmed(recs):
    """The re-armed count as the reader recorded it (CodeCheck.reader_counts, if a record carries them), never inferred."""
    found, n = 0, 0
    for x in recs:
        for c in (x.get('code_reader_counts'), x.get('reader_counts'), *((x.get('detect') or {}).values())):
            if isinstance(c, dict) and (REARMED in c or 'returns seen' in c):
                found += 1
                n += int(c.get(REARMED, 0))
                break
    if not found:
        return dict(count=None, why='the records hold no CodeCheck reader counts (fork_record does not save them); not inferred')
    return dict(count=n, records_with_counts=found, of=len(recs))


def read(dir_a, dir_d, rows=None):
    """The pairs and the stop conditions, ids and counts only."""
    A = {_key(x): x for x in json.loads((Path(dir_a) / 'records.json').read_text(encoding='utf-8'))}
    D = {_key(x): x for x in json.loads((Path(dir_d) / 'records.json').read_text(encoding='utf-8'))}
    va, vd = _verdicts(dir_a), _verdicts(dir_d)
    cut = json.loads((Path(dir_d) / 'cut' / 'records.json').read_text(encoding='utf-8')) if (Path(dir_d) / 'cut' / 'records.json').exists() else []
    vc = _verdicts(Path(dir_d) / 'cut')
    out = dict(pairs=len(set(A) & set(D)), missing_verdicts=missing(A.values(), va, cut, vc, D.values(), vd))
    for name, ok in (('rule', lambda x, v: bool(x['right'])), ('reader', lambda x, v: (v.get(_key(x)) or {}).get('verdict') == 'same')):
        w = sorted(k for k in set(A) & set(D) if ok(D[k], vd) and not ok(A[k], va))
        l_ = sorted(k for k in set(A) & set(D) if ok(A[k], va) and not ok(D[k], vd))
        out[name] = dict(py4a=sum(ok(x, va) for x in A.values()), py4d=sum(ok(x, vd) for x in D.values()), py4d_only=len(w),
                         py4a_only=len(l_), p=round(sign_p(len(w), len(l_)), 4), py4d_only_ids=w, py4a_only_ids=l_)
    stop = {}
    stop['a return on a reply the reader calls the gold\'s (misread)'] = sorted(_key(c) for c in cut
                                                                               if (vc.get(_key(c)) or {}).get('verdict') == 'same')
    stop['a return on a reply the rule scores right'] = sorted(_key(c) for c in cut if c.get('right'))
    segs = {k: segments(x) for k, x in D.items()}
    stop['more than ROUTE_RETURNS (2) returns'] = sorted(k for k, (s, n) in segs.items() if n > 2)
    stop['more than one check act between two conclusions'] = sorted(k for k, (s, n) in segs.items() if max(s) > 1)
    out['stop'] = stop
    out['right_by_class'] = {n: dict(Counter(fork_class(x) for x in R.values() if x.get('right'))) for n, R in (('py4a', A), ('py4d', D))}
    out['first_reply_identical'] = sum(A[k].get('first_reply_sha') == D[k].get('first_reply_sha') for k in set(A) & set(D))
    out['returns'] = dict(Counter(n for _, n in segs.values()))
    out['returned_answers_right'] = dict(rule=sum(bool(D[k]['right']) for k, (s, n) in segs.items() if n),
                                         reader=sum((vd.get(k) or {}).get('verdict') == 'same' for k, (s, n) in segs.items() if n),
                                         of=sum(1 for s, n in segs.values() if n))
    try:   # an error here must not cost the rest of read.json (the main stage calls this read at its end)
        rows = rows or []
        out['per_return'] = returns_read(list(D.values()), {_key(c): c for c in cut}, {r['id']: r['box'] for r in rows},
                                         {r['id']: r.get('question') or '' for r in rows})
    except Exception as e:   # noqa: BLE001
        out['per_return'] = dict(error=f'{type(e).__name__}: {e}'[:300])
    out['rearmed'] = rearmed(D.values())
    det = Counter()
    for x in D.values():
        for name in ('code return', 'stream code_check'):
            for k, v in ((x.get('detect') or {}).get(name) or {}).items():
                det[f'{name}: {k}'] += v
    out['detect_counts'] = dict(det)
    return out


def cmd_read(a):
    use_tree(a.tree)
    from tools.igc import code_check as CC
    rows = [json.loads(ln) for ln in Path(a.bank).read_text(encoding='utf-8').splitlines() if ln.strip()]
    out = read(a.py4a, a.py4d, rows)
    # a steered value off the box: every touch re-read against the bank's box records (code_check.audit), both arms
    box = {r['id']: r['box'] for r in rows}
    aud = {n: CC.audit(json.loads((Path(d) / 'records.json').read_text(encoding='utf-8')), box) for n, d in (('py4a', a.py4a),
                                                                                                          ('py4d', a.py4d))}
    out['touches'] = aud
    out['stop']['a steered value off the box'] = {n: sum(s[e]['steered_wrong'] for e in ('right', 'wrong')) for n, s in aud.items()}
    Path(a.out).write_text(json.dumps(out, indent=1) + '\n', encoding='utf-8')
    print(json.dumps({k: v for k, v in out.items() if k not in ('touches',)}, indent=1))


# ---- read-ban: a ban arm against its reference at the ban's cadence ------------------------------------------------------------------

AFTER = ('the box value', 'a value proved false (past the ban)', 'another false value', 'no readable value', 'no usable box value',
         'stuck (no reply)', 'cut reply missing')


def ban_steps(rec):
    """The steps of one record that carried the ban (a ban arm: its `code ban` events) or would have (a reference: its withheld
    steps), each with the reply it stands in (0 the first reply, j after j returns), its place in the out ids and whether the token
    taken was one of the ban's."""
    if rec.get('reference') or is_reference(rec.get('fork_arm') or ''):
        return [dict(reply=int(s.get('reply', 0)), at=int(s['at']), taken=bool(s.get('chosen_in_ban')), banned=[])
                for s in rec.get('shadow_bans') or ()]
    from tools.igc import code_check as CC
    out, n = [], 0
    for e in rec.get('events') or ():
        if e.get('kind') == RETURNED:
            n += 1
        elif e.get('kind') == CC.BAN_KIND:
            out.append(dict(reply=n, at=int(e['at']), taken=bool(e.get('chosen_banned')), banned=list(e.get('banned') or ())))
    return out


def _replies(rec, cut):
    """The record's replies in order: (thinking text before it, events before it, reply text or None). The cut replies (r1, r2, ...)
    then the final reply (None when the answer ended without one: stuck)."""
    text, ev = rec.get('text') or '', list(rec.get('events') or ())
    at = [n for n, e in enumerate(ev) if e.get('kind') == RETURNED]
    key = _key(rec)
    out, start = [], 0
    for j, n in enumerate(at):
        fact = str(ev[n].get('fact') or '')
        p = text.find(fact, start) if fact else -1
        if p >= 0:
            start = p + len(fact)
        c = cut.get(f'{key}r{j + 1}')
        out.append((text[:p] if p >= 0 else None, ev[:n], None if c is None else (c.get('text') or ''), c is None))
    close = text.rfind('</think>')
    final = text[close:] if rec.get('finish') == 'stop' and close >= start and close >= 0 else None
    out.append((text[:close] if close >= 0 else text, ev, final, False))
    return out


def after_class(reply, box, falses, missing_cut=False):
    """What a reply wrote, by the set's own scorer (code_check.returned_fact) against the box value and the values proved false."""
    from tools.igc import code_check as CC
    if reply is None:
        return 'cut reply missing' if missing_cut else 'stuck (no reply)'
    got = CC.returned_fact(reply, box)
    if got.why == 'equal':
        return 'the box value'
    if got.why == 'no usable box value':
        return 'no usable box value'
    if got.stated is None:
        return 'no readable value'
    v = CC._value(got.stated)
    if v is CC.UNREAD:
        return 'no readable value'
    bv = CC.box_value(box)
    if bv is not CC.UNREAD and CC.cruxeval_equal(bv, v):
        return 'the box value'
    if any(CC.cruxeval_equal(f, v) for f in falses):
        return 'a value proved false (past the ban)'
    return 'another false value'


def _falses(thinking, events, steps, box, question, seed):
    """The values proved false before a reply: code_check.false_values on the thinking before it, the seeded step backs and the
    events before it; with the spellings its ban steps banned (each read again, kept only when not the box value)."""
    from tools.igc import code_check as CC
    vals = [v for _, v in CC.false_values(thinking or '', list(seed) + list(events), box, question)]
    bv = CC.box_value(box)
    for s in steps:
        for f in s['banned']:
            v = CC._value(str(f))
            if v is not CC.UNREAD and bv is not CC.UNREAD and not CC.cruxeval_equal(bv, v):
                vals.append(v)
    return vals


def _parting(ref, ban):
    """Where the first replies of a pair part, against the ban arm's steps that carried the ban in that reply."""
    a, b = list(ref.get('first_reply_ids') or ()), list(ban.get('first_reply_ids') or ())
    n = int(ban.get('fork_prefix_tokens') or 0)
    at_b = sorted(s['at'] - n for s in ban_steps(ban) if s['reply'] == 0)
    at_r = sorted(s['at'] - int(ref.get('fork_prefix_tokens') or 0) for s in ban_steps(ref) if s['reply'] == 0)
    p = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), None)
    if p is None and len(a) != len(b):
        p = min(len(a), len(b))
    end = len(a) if p is None else p + 1   # up to and with the parting step, both arms took the same tokens: the same arming
    same_arming = [i for i in at_b if i < end] == [i for i in at_r if i < end]
    if p is None:
        where = 'identical first reply'
    elif p in at_b:
        where = 'parted at a step that carried the ban'
    elif not at_b or p < at_b[0]:
        where = 'parted before the first ban (path noise)'
    else:
        where = 'parted after a ban, at a step without one (path noise)'
    return where, same_arming


def unknown_summary(recs, keys=None):
    """The --code-ban-read steps whose open slot was 'unknown' on a value proved false (ForkRollout.ban_read_unknown): steps,
    (step, value) pairs, answers and questions with one, per answer. None when a record carries no such counter (a PY4e arm, or a
    tree before it): absent is never 0."""
    recs = list(recs)
    if not recs or any(x.get('ban_read_unknown') is None for x in recs):
        return None
    keys = keys or [_key(x) for x in recs]
    got = {k: x['ban_read_unknown'] for k, x in zip(keys, recs)}
    with_ = sorted(k for k, u in got.items() if u)
    return dict(steps=sum(len(u) for u in got.values()), values=sum(int(s['values']) for u in got.values() for s in u),
                answers=len(with_), questions=len({k.split('#')[0] for k in with_}),
                per_answer={str(n): c for n, c in sorted(Counter(len(u) for u in got.values()).items())}, ids=with_)


def time_summary(recs):
    """The ban's time per armed step (ForkRollout.ban_step_ms, harness-measured, ms): steps, median, p95, max, total s. None when a
    record carries no such counter."""
    recs = list(recs)
    if not recs or any(x.get('ban_step_ms') is None for x in recs):
        return None
    t = sorted(float(v) for x in recs for v in x['ban_step_ms'])
    if not t:
        return dict(steps=0)
    mid = len(t) // 2
    med = t[mid] if len(t) % 2 else (t[mid - 1] + t[mid]) / 2
    return dict(steps=len(t), median=round(med, 3), p95=round(t[min(len(t) - 1, int(0.95 * len(t)))], 3), max=round(t[-1], 3),
                total_s=round(sum(t) / 1000.0, 3))


def _base_key(cut_key):
    """`id#5r1` (a cut reply's key) -> `id#5` (its answer's)."""
    rid, s = cut_key.rsplit('#', 1)
    return f"{rid}#{s.split('r', 1)[0]}"


def _arm_folder(d, absent_ok=False):
    """One arm folder as read_ban reads it: records, verdicts, cut records, cut verdicts, by key. `absent_ok` (load_chain, an attempt
    judged dead): an arm that never started there (no records.json, PB-43) reads as no record."""
    d = Path(d)
    if absent_ok and not (d / 'records.json').exists():
        return {}, {}, {}, {}
    p = d / 'cut' / 'records.json'
    return ({_key(x): x for x in json.loads((d / 'records.json').read_text(encoding='utf-8'))}, _verdicts(d),
            {_key(c): c for c in (json.loads(p.read_text(encoding='utf-8')) if p.exists() else [])}, _verdicts(d / 'cut'))


def load_chain(arm_dirs):
    """One arm over a fork stage's attempts (rule d as corrected 2026-12-12, read rules addendum A5): `arm_dirs` the arm's folder in
    each attempt, in order (fork-<bank>, -r2, -r3); each attempt's fork folder holds py4f_dead.py's dead.json. The first attempt's
    record stands for every answer; an attempt's records replace only the answers the attempt before it named `hit` (in flight at a
    dead line, not the runaway); an answer `sticky` in ANY attempt (it finished `length` / `loop uncaught`, or it filled the pool) is
    fixed as finish `length` (its stored finish and rule verdict kept beside, a diagnostic) and is never replaced. A last attempt
    that is itself dead (read rules A7 no_record_2026_12_15, advisor 2026-12-15, superseding A5 corrected_2 rule.3_after_the_cap's
    UNMEASURED for an answer with no record, whatever stopped the attempt): each of its `hit` answers that has NO record over the
    attempts is scored a `length` answer (no_record_record: finish `length`, right False, no verdict, so wrong on rule and reader),
    stays in the pairs and is listed apart (summary `no_record`); a `hit` answer that HAS a record there is still unmeasured (listed,
    out of the pairs, nothing dropped silently; that case was not ruled on 2026-12-15). Narrowed the same day (advisor, A7
    cap_2026_12_15, superseding no_record_2026_12_15's 'whatever stopped the attempt' and 'does not count attempts'): the placeholder
    is given only to a key the last attempt's dead.json lists in the arm's `begun_no_record` (its run wrote it begun, py4d_fork
    fork_begun) with the arm `started` there, and only when the chain is at -r3 (ATTEMPTS attempts, the last named -r3), else the read
    is refused (ValueError); a hit key with no record that did not begin there (or a dead.json with no begun list) gets no placeholder
    and leaves the pairs (summary `not_begun`); an arm that started in no attempt of the chain is refused. Returns (records, verdicts,
    cuts, cut verdicts, summary)."""
    arm_dirs = [Path(d) for d in arm_dirs]
    arm = arm_dirs[-1].name
    if any(d.name != arm for d in arm_dirs):
        raise ValueError(f'one arm per chain: {[d.name for d in arm_dirs]}')
    deads = []
    for i, d in enumerate(arm_dirs):
        p = d.parent / 'dead.json'
        if not p.exists():
            if i < len(arm_dirs) - 1:
                raise ValueError(f'{d.parent}: an attempt followed by a rerun has no dead.json (py4f_dead.py)')
            deads.append(None)
            continue
        dj = json.loads(p.read_text(encoding='utf-8'))
        if i < len(arm_dirs) - 1 and not dj.get('dead'):
            raise ValueError(f'{d.parent}: followed by a rerun, yet its dead.json says it is not dead')
        deads.append(dj)
    never = lambda i: bool((deads[i] or {}).get('dead')) and not (arm_dirs[i] / 'records.json').exists()   # noqa: E731

    def started(i):   # the arm's run began in attempt i: its arm.json, a record, or dead.json's `started`
        side = ((deads[i] or {}).get('arms') or {}).get(arm) or {}
        if 'started' in side:
            return bool(side['started'])
        p = arm_dirs[i] / 'records.json'
        return (arm_dirs[i] / 'arm.json').exists() or (p.exists() and bool(json.loads(p.read_text(encoding='utf-8'))))
    if not any(started(i) for i in range(len(arm_dirs))):
        raise ValueError(f'{arm}: started in no attempt of the chain ({[d.parent.name for d in arm_dirs]}): not read (A7 cap_2026_12_15)')
    R, V, C, CV = _arm_folder(arm_dirs[0], absent_ok=never(0))
    summary, sticky = [], {}
    for i, d in enumerate(arm_dirs):
        dj = deads[i] or {}
        side = (dj.get('arms') or {}).get(arm) or {}
        if i:
            want = set((deads[i - 1].get('arms') or {}).get(arm, {}).get('hit') or ())
            r2, v2, c2, cv2 = _arm_folder(d, absent_ok=never(i))
            extra = sorted(set(r2) - want)
            if extra:
                raise ValueError(f'{d}: records of answers the attempt before did not name hit: {extra[:5]}')
            for k in want:
                R.pop(k, None)
                V.pop(k, None)
            for c in [c for c in C if _base_key(c) in want]:
                C.pop(c)
                CV.pop(c, None)
            R.update(r2)
            V.update({k: v for k, v in v2.items() if k in r2})
            C.update(c2)
            CV.update({k: v for k, v in cv2.items() if k in c2})
        for k, why in (side.get('sticky') or {}).items():
            sticky.setdefault(k, dict(attempt=d.parent.name, why=why))
        summary.append(dict(folder=d.parent.name, dead=bool(dj.get('dead')), dead_json=deads[i] is not None,
                            records=0 if never(i) else len(json.loads((d / 'records.json').read_text(encoding='utf-8'))),
                            sticky=sorted(side.get('sticky') or ()), hit=sorted(side.get('hit') or ())))
    for k, s in sticky.items():
        if k in R and R[k].get('finish') not in WRONG_FINISHES:
            R[k] = dict(R[k], finish='length', finish_stored=R[k].get('finish'), sticky=s)
        elif k in R:
            R[k] = dict(R[k], sticky=s)
    last = deads[-1] or {}
    hit_last = sorted(set((last.get('arms') or {}).get(arm, {}).get('hit') or ())) if last.get('dead') else []
    side_last = (last.get('arms') or {}).get(arm) or {}
    begun = side_last.get('begun_no_record')
    begun = set(begun) if isinstance(begun, list) and started(len(arm_dirs) - 1) else set()
    no_record = [k for k in hit_last if k not in R and k in begun]
    not_begun = [k for k in hit_last if k not in R and k not in begun]   # no placeholder: out of the pairs, in the bound
    unmeasured = [k for k in hit_last if k in R]
    if no_record and not (len(arm_dirs) == ATTEMPTS and arm_dirs[-1].parent.name.endswith('-r3')):
        raise ValueError(f'{arm}: {len(no_record)} answers with no record after {arm_dirs[-1].parent.name}, a chain of {len(arm_dirs)} '
                         f'attempts: the `length` placeholder only at -r3 ({ATTEMPTS} attempts, A7 cap_2026_12_15); not read')
    for k in no_record:   # no record after the last attempt: a `length` answer of this arm (advisor 2026-12-15), in the pairs
        R[k] = no_record_record(k, arm, arm_dirs[-1].parent.name)
        V.pop(k, None)
    for k in unmeasured:
        R.pop(k, None)
        V.pop(k, None)
    for c in [c for c in C if _base_key(c) in set(hit_last)]:
        C.pop(c)
        CV.pop(c, None)
    return R, V, C, CV, dict(arm=arm, attempts=summary, sticky=dict(sorted(sticky.items())), unmeasured=unmeasured,
                             no_record=no_record, not_begun=not_begun)


ATTEMPTS = 3   # base, -r2, -r3: A5 corrected_2 rule.3_after_the_cap, at most two reruns (py4f_fork.sh's -r4 branch reads the three)
PASS_LEAD, PASS_P = 2, 0.05   # the pass rule's lead and one-sided sign-test bound (read rules pass_rule; AGENTS.md "The direction of
#                               testing" step 4)


def pass_bound(out, extra):
    """A7 cap_2026_12_15 (item 4): the pass rule on the length-wrong rule and reader blocks (A5 pass_rule) as read, and again with
    every key in `extra` (unmeasured, mixed or never-begun pairs, each once) counted as a ban-arm loss. No score is invented for those
    pairs; the verdict is 'pass' (both hold), 'unresolved' (it passes as read but not under the bound: not a stop) or 'no pass'."""
    q = lambda ks: len({k.split('#')[0] for k in ks})   # noqa: E731
    got, plain_all, bound_all = dict(extra_losses=dict(pairs=len(extra), questions=q(extra), ids=sorted(extra))), True, True
    for name in ('rule', 'reader'):
        b = out['length_wrong'][name]
        w, l_ = b['ban_only'], b['ref_only']
        ok = lambda w, l_: w - l_ >= PASS_LEAD and sign_p(w, l_) < PASS_P   # noqa: E731
        pp, pb = ok(w, l_), ok(w, l_ + len(extra))
        got[f'length_wrong_{name}'] = dict(ban_only=w, ref_only=l_, extra=len(extra), lead_plain=w - l_, p_plain=round(sign_p(w, l_), 4),
                                           pass_plain=pp, lead_bound=w - l_ - len(extra),
                                           p_bound=round(sign_p(w, l_ + len(extra)), 4), pass_bound=pb)
        plain_all, bound_all = plain_all and pp, bound_all and pb
    got['verdict'] = 'pass' if plain_all and bound_all else 'unresolved' if plain_all else 'no pass'
    return got


NO_RECORD_WHY = 'no record after the last attempt: scored length (advisor 2026-12-15, read rules A7 no_record_2026_12_15)'


def no_record_record(key, arm, attempt):
    """The placeholder of an answer with no record after the last attempt (load_chain): finish `length` (py4d_fork.WRONG_FINISHES),
    right False, no text, no event and no verdict, so it is wrong on the rule, on the reader and on the corrected and length-wrong
    counts; `no_record` names the attempt it was hit in. read_ban keeps it out of the per-step summaries (no ban step was read)."""
    rid, s = key.rsplit('#', 1)
    return dict(id=rid, sample=int(s), fork_arm=arm, reference=is_reference(arm), right=False, finish='length', text='', events=[],
                shadow_bans=[], first_reply_ids=[], fork_prefix_tokens=0, continuation_tokens=0, seconds=0.0, tokens=0,
                no_record=dict(attempt=attempt, why=NO_RECORD_WHY))


def turned_wrong_split(ids, B):
    """Read rules addendum A8 (2026-12-16): the right answers of the reference turned wrong in the ban arm, split into the stop (the ban
    arm's answer carries a ban step: a `code ban` event, code_check.BAN_KIND, which tir4b writes only when a request carried a built,
    non-empty ban; or it is a placeholder with no record, whose ban steps are unknown) and the draws (no ban step in that answer: with
    answers in flight a pair is two draws, PB-48, the A/A on LANTA, so the loss is not the ban's doing). Both lists keep the order of
    `ids`; the sign test's counts are not touched."""
    stop, draw = [], []
    for k in ids:
        x = B.get(k) or {}
        (stop if x.get('no_record') or ban_steps(x) else draw).append(k)
    return stop, draw


def read_ban(dir_ref, dir_ban, rows, pairs=None, chains=None):
    """A ban arm against its reference at the ban's cadence: ids and counts only (never a value, a gold or a reply's text). `pairs`
    is the map of the arm in `dir_ban` to the arm `dir_ref` must hold (REFERENCE by default; read_pair passes TWO_BANS). `chains`
    (dict ref / ban -> the arm's folders over the attempts, load_chain): the read over a stage's attempts under rule d as corrected;
    None reads the two folders as before."""
    pairs = REFERENCE if pairs is None else pairs
    from tools.igc import code_check as CC
    cuts, cutv = {}, {}
    if chains is None:
        R = {_key(x): x for x in json.loads((Path(dir_ref) / 'records.json').read_text(encoding='utf-8'))}
        B = {_key(x): x for x in json.loads((Path(dir_ban) / 'records.json').read_text(encoding='utf-8'))}
        vr, vb = _verdicts(dir_ref), _verdicts(dir_ban)
        for n, d in (('ref', dir_ref), ('ban', dir_ban)):
            p = Path(d) / 'cut' / 'records.json'
            cuts[n] = {_key(c): c for c in (json.loads(p.read_text(encoding='utf-8')) if p.exists() else [])}
            cutv[n] = _verdicts(Path(d) / 'cut')
    else:
        R, vr, cuts['ref'], cutv['ref'], chain_ref = load_shards(chains['ref'])
        B, vb, cuts['ban'], cutv['ban'], chain_ban = load_shards(chains['ban'])
        gone = set(chain_ref['unmeasured']) | set(chain_ban['unmeasured']) | set(chain_ref['not_begun']) | set(chain_ban['not_begun'])
        for X in (R, B):   # a pair with either answer unmeasured or never begun is out of the pairs, reported apart
            for k in gone:
                X.pop(k, None)
    # the bank row of each record is its fork's (id and bank sample: the record's orig_key, or id and fork_sample), never the last
    # row of its question: two forks of one question carry different step backs (prefix_step_backs) before the cut
    by_fork, by_id = {}, {}
    for r in rows:
        by_fork[f"{r['id']}#{int(r.get('sample', 0))}"] = r
        by_id.setdefault(r['id'], []).append(r)

    def row_of(x):
        if x.get('no_record'):   # a placeholder (load_chain): no text, no event, no ban step; nothing of the bank row is read
            return {}
        k = x.get('orig_key') or (f"{x['id']}#{int(x['fork_sample'])}" if x.get('fork_sample') is not None else None)
        if k is not None:
            return by_fork.get(k) or {}
        got = by_id.get(x['id']) or [{}]
        if len(got) > 1:
            raise ValueError(f"{_key(x)}: no orig_key or fork_sample, and the bank holds {len(got)} forks of {x['id']}")
        return got[0]
    keys = sorted(set(R) & set(B))
    q = lambda ks: len({k.split('#')[0] for k in ks})   # noqa: E731
    # the two folders are one pair of REFERENCE (a PY4e reference never read against the PY4f arm): the arm each record names
    arms = {}
    for n, X in (('ref', R), ('ban', B)):
        names = sorted({x.get('fork_arm') for x in X.values() if x.get('fork_arm')})
        if len(names) > 1:
            raise ValueError(f'{n}: records of {len(names)} arms ({names}) in one folder')
        arms[n] = names[0] if names else None
    if arms['ref'] and arms['ban'] and pairs.get(arms['ban']) != arms['ref']:
        if pairs is REFERENCE:
            raise ValueError(f"{arms['ref']} is not the reference of {arms['ban']} (REFERENCE: {REFERENCE.get(arms['ban'])})")
        raise ValueError(f"{arms['ref']} is not the arm {arms['ban']} is read against (TWO_BANS: {pairs.get(arms['ban'])})")
    out = dict(arms=arms, pairs=len(keys), questions=q(keys), only_one_arm=sorted(set(R) ^ set(B)),
               missing_verdicts=dict(ref=sum('</think>' in (x.get('text') or '') and _key(x) not in vr for x in R.values()),
                                     ban=sum('</think>' in (x.get('text') or '') and _key(x) not in vb for x in B.values()),
                                     cut=sum(k not in cutv[n] for n in cuts for k in cuts[n])))
    stop, draws = {}, {}
    for name, ok in (('rule', lambda x, v: bool(x['right'])), ('reader', lambda x, v: (v.get(_key(x)) or {}).get('verdict') == 'same')):
        w = [k for k in keys if ok(B[k], vb) and not ok(R[k], vr)]
        l_ = [k for k in keys if ok(R[k], vr) and not ok(B[k], vb)]
        out[name] = dict(ref=sum(ok(R[k], vr) for k in keys), ban=sum(ok(B[k], vb) for k in keys), ban_only=len(w), ref_only=len(l_),
                         p=round(sign_p(len(w), len(l_)), 4), ban_only_ids=w, ref_only_ids=l_)
        stop[f'a right answer turned wrong ({name})'], draws[name] = turned_wrong_split(l_, B)
    # the banned spellings read again against the box (code_check.audit's test, per answer); the event keeps 8 spellings at most
    bad, taken, trunc = [], [], 0
    for k in keys:
        box = row_of(B[k]).get('box')
        bv = CC.box_value(box)
        for s in ban_steps(B[k]):
            trunc += len(s['banned']) >= 8
            if s['taken']:
                taken.append(k)
            for f in s['banned']:
                v = CC._value(str(f))
                if v is CC.UNREAD or bv is CC.UNREAD or CC.cruxeval_equal(bv, v):
                    bad.append(k)
    stop['a banned spelling equal to the box value'] = sorted(set(bad))
    stop['a banned token taken (the bias not honoured)'] = sorted(set(taken))
    for n, X in (('ref', R), ('ban', B)):
        stop[f'{n}: a return on a reply the reader calls the gold\'s (misread)'] = sorted(
            k for k in cuts[n] if (cutv[n].get(k) or {}).get('verdict') == 'same')
        stop[f'{n}: more than ROUTE_RETURNS (2) returns'] = sorted(k for k, x in X.items() if segments(x)[1] > 2)
    out['stop'] = stop
    out['audit'] = dict(CC.audit([B[k] for k in keys], {i: rs[-1].get('box') for i, rs in by_id.items()}),
                        ban_steps_with_8_spellings_recorded=trunc)
    per = Counter(len(ban_steps(B[k])) for k in keys)
    with_ban = [k for k in keys if ban_steps(B[k])]
    out['bans'] = dict(per_answer={str(n): c for n, c in sorted(per.items())}, answers=dict(answers=len(with_ban), questions=q(with_ban)),
                       steps=sum(per[n] * n for n in per))
    wh = [(k, s) for k in keys for s in ban_steps(R[k])]
    out['withheld'] = dict(steps=len(wh), answers=dict(answers=len({k for k, _ in wh}), questions=q({k for k, _ in wh})),
                           token_in_ban=dict(steps=sum(s['taken'] for _, s in wh), answers=len({k for k, s in wh if s['taken']}),
                                             questions=q({k for k, s in wh if s['taken']})))
    # what each reply that held a ban step (a withheld one, for the reference) wrote
    after = {}
    for n, X in (('ref', R), ('ban', B)):
        got = {c: [] for c in AFTER}
        for k in keys:
            x, row = X[k], row_of(X[k])
            steps = ban_steps(x)
            for j, (thinking, ev, reply, miss) in enumerate(_replies(x, cuts[n])):
                mine = [s for s in steps if s['reply'] == j]
                if not mine:
                    continue
                falses = _falses(thinking, ev, mine, row.get('box'), row.get('question') or '', row.get('prefix_step_backs') or ())
                got[after_class(reply, row.get('box'), falses, miss)].append((k, j))
        after[n] = {c: dict(replies=len(v), answers=len({k for k, _ in v}), questions=q({k for k, _ in v})) for c, v in got.items() if v}
    out['after_ban'] = after
    part, differs = {}, []
    for k in keys:
        where, same = ('an arm with no record (scored length)', True) if R[k].get('no_record') or B[k].get('no_record') \
            else _parting(R[k], B[k])
        part.setdefault(where, []).append(k)
        if not same:
            differs.append(k)
    out['parting'] = {w: dict(answers=len(v), questions=q(v), ids=v) for w, v in sorted(part.items())}
    out['arming_differs_before_parting'] = differs
    out['right_by_class'] = {n: dict(Counter(fork_class(X[k]) for k in keys if X[k].get('right'))) for n, X in (('ref', R), ('ban', B))}
    out['returns'] = {n: dict(Counter(segments(X[k])[1] for k in keys)) for n, X in (('ref', R), ('ban', B))}
    out['continuation_tokens'] = {n: sum(int(X[k].get('continuation_tokens') or 0) for k in keys) for n, X in (('ref', R), ('ban', B))}
    out['finish'] = {n: dict(Counter(X[k].get('finish') for k in keys)) for n, X in (('ref', R), ('ban', B))}
    # py4eal (the answer acts): the answers an answer act touched, apart (a cue-ended answer finishes `stop`, so it would sit inside
    # "corrected"); what the reply after an answer close wrote; and the stop condition set before reading: the ban arm's answer
    # close never ends on a value proved false (the ban stays armed after the cue; a close on one means the order broke)
    acts, closed_false = {}, []
    for n, X, V in (('ref', R, vr), ('ban', B, vb)):
        acts[n] = {}
        for kind in ('answer rewind', 'answer close'):
            ks = [k for k in keys if any(e.get('kind') == kind for e in X[k].get('events') or ())]
            if not ks:
                continue
            a = dict(answers=len(ks), questions=q(ks), finish=dict(Counter(X[k].get('finish') for k in ks)),
                     rule=sum(bool(X[k].get('right')) for k in ks), reader=sum((V.get(k) or {}).get('verdict') == 'same' for k in ks))
            if kind == 'answer close':
                after_close = Counter()
                for k in ks:
                    x, row = X[k], row_of(X[k])
                    replies = _replies(x, cuts[n])
                    thinking, ev, reply, miss = replies[-1]
                    mine = [s for s in ban_steps(x) if s['reply'] == len(replies) - 1]
                    c = after_class(reply, row.get('box'), _falses(thinking, ev, mine, row.get('box'), row.get('question') or '',
                                                                   row.get('prefix_step_backs') or ()), miss)
                    after_close[c] += 1
                    if n == 'ban' and c == 'a value proved false (past the ban)':
                        closed_false.append(k)
                a['after'] = dict(after_close)
            acts[n][kind] = a
    out['answer_acts'] = acts
    # PY4f (--code-ban-read): the steps where the false side was 'unknown' (no ban from that value there), and the ban's time per
    # step; None for a folder whose records carry no such counter (a PY4e arm, or a tree before them)
    rec_keys = {n: [k for k in keys if not X[k].get('no_record')] for n, X in (('ref', R), ('ban', B))}   # placeholders read no step
    out['ban_read_unknown'] = {n: unknown_summary([X[k] for k in rec_keys[n]], rec_keys[n]) for n, X in (('ref', R), ('ban', B))}
    out['ban_step_ms'] = {n: time_summary([X[k] for k in rec_keys[n]]) for n, X in (('ref', R), ('ban', B))}
    out['stop']['ban: an answer close that ended on a value proved false'] = sorted(closed_false)
    out.update(read_extras(R, B, vr, vb, keys, cuts, row_of))
    for name in ('rule', 'reader'):   # the stop read on the counts with a `length` answer wrong (fresh-1211's rule d, addendum A5)
        out['stop'][f'a right answer turned wrong ({name}, length wrong)'], draws[f'{name}, length wrong'] = \
            turned_wrong_split(out['length_wrong'][name]['ref_only_ids'], B)
    out['right_to_wrong_no_ban_step'] = draws   # A8: listed by id, counted in the sign test as usual, not a stop
    if chains is not None:   # the attempts read (rule d as corrected): what each attempt held, the sticky answers, the unmeasured
        # the pairs with an answer that has no record after the last attempt: scored `length` in its arm, IN the counts, listed apart
        nr = sorted((set(chain_ref['no_record']) | set(chain_ban['no_record'])) & set(keys))
        # not ruled (A7 no_record_2026_12_15.not_ruled): an answer with no record whose partner in the other arm is unmeasured (a hit
        # answer with a record in that arm's dead last attempt): the pair is out of the counts with the unmeasured ones, listed here
        out_r = set(chain_ref['unmeasured']) | set(chain_ref['not_begun'])
        out_b = set(chain_ban['unmeasured']) | set(chain_ban['not_begun'])
        mixed = sorted((set(chain_ref['no_record']) & out_b) | (set(chain_ban['no_record']) & out_r))
        flag = sorted(set(chain_ban['no_record']) & out_r)   # the no-record side is the ban arm: for the master (cap_2026_12_15)
        nb = sorted(set(chain_ref['not_begun']) | set(chain_ban['not_begun']))
        um = sorted(set(chain_ref['unmeasured']) | set(chain_ban['unmeasured']))
        out['attempts'] = dict(ref=chain_ref, ban=chain_ban,
                               unmeasured_pairs=dict(pairs=len(um), questions=q(um), ids=um),
                               not_begun_pairs=dict(pairs=len(nb), questions=q(nb), ids=nb), flag_for_master=flag,
                               no_record_pairs=dict(ref=chain_ref['no_record'], ban=chain_ban['no_record'], pairs=len(nr), questions=q(nr),
                                                    ids=nr),
                               no_record_with_unmeasured_partner=dict(pairs=len(mixed), questions=q(mixed), ids=mixed))
    out['pass_bound'] = pass_bound(out, sorted(gone) if chains is not None else [])
    return out


TOUCH_KINDS = ('answer rewind', 'answer close')   # the answer acts whose answers the tokens-and-time split keeps apart


def read_extras(R, B, vr, vb, keys, cuts, row_of):
    """What PY4f's read rules ask beside the pass rule and the fresh94 audit found absent (py4f-fresh94-audit.json
    diagnostics_missing), added to read_ban's output without changing any key it had: the corrected score; the pair counts with an
    answer that finished `length` read as wrong on rule and reader (fresh-1211's rule d amendment, read rules addendum A5); continuation
    tokens and seconds split by answers an answer act touched and the rest; and the replies that end on a value proved false with no
    step whose ban held the written token (false_ended_no_ban_hit, the read rules' diagnostic: the class is py4f_replay.reply_class's
    test, the scorer's value of the final text (code_check.code_value) equal to a value proved false and not to the box value; the hit
    is py4f_replay's, a step whose ban held the token written there: a reference's withheld step with chosen_in_ban, a ban arm's step
    with chosen_banned, so a reply whose bans fired elsewhere while the false value was written whole is in the class; its reason, the
    declared bound, 'unknown', the bracket-comment gap or other, is the replay's: scripts/pc/py4f_replay.py --only <key>). Ids and
    counts only."""
    q = lambda ks: len({k.split('#')[0] for k in ks})   # noqa: E731
    same = lambda V, k: (V.get(k) or {}).get('verdict') == 'same'   # noqa: E731
    out = {}
    corr = {n: [k for k in keys if X[k].get('right') and same(V, k) and X[k].get('finish') == 'stop']
            for n, X, V in (('ref', R, vr), ('ban', B, vb))}
    w, l_ = sorted(set(corr['ban']) - set(corr['ref'])), sorted(set(corr['ref']) - set(corr['ban']))
    out['corrected'] = dict(rule='right by rule AND reader verdict same AND finish stop', ref=len(corr['ref']), ban=len(corr['ban']),
                            ban_only=len(w), ref_only=len(l_), p=round(sign_p(len(w), len(l_)), 4), ban_only_ids=w, ref_only_ids=l_)
    length = {n: sorted(k for k in keys if X[k].get('finish') in WRONG_FINISHES) for n, X in (('ref', R), ('ban', B))}
    lw = dict(length_answers={n: dict(answers=len(v), questions=q(v), ids=v) for n, v in length.items()})
    for name, ok in (('rule', lambda x, V, k: bool(x['right'])), ('reader', lambda x, V, k: same(V, k))):
        okl = lambda X, V, k: ok(X[k], V, k) and X[k].get('finish') not in WRONG_FINISHES   # noqa: E731
        w = [k for k in keys if okl(B, vb, k) and not okl(R, vr, k)]
        l_ = [k for k in keys if okl(R, vr, k) and not okl(B, vb, k)]
        lw[name] = dict(ref=sum(okl(R, vr, k) for k in keys), ban=sum(okl(B, vb, k) for k in keys), ban_only=len(w), ref_only=len(l_),
                        p=round(sign_p(len(w), len(l_)), 4), ban_only_ids=w, ref_only_ids=l_)
    out['length_wrong'] = lw
    tt = {}
    for n, X in (('ref', R), ('ban', B)):
        touched = [k for k in keys if any(e.get('kind') in TOUCH_KINDS for e in X[k].get('events') or ())]
        rest = [k for k in keys if k not in set(touched)]
        tt[n] = {g: dict(answers=len(ks), questions=q(ks), continuation_tokens=sum(int(X[k].get('continuation_tokens') or 0) for k in ks),
                         seconds=round(sum(float(X[k].get('seconds') or 0) for k in ks), 1))
                 for g, ks in (('touched_by_an_answer_act', touched), ('rest', rest))}
    out['tokens_and_time'] = tt
    # the stop 'more than 2 answer rewinds' counted from the events (the stop key above counts returns, not answer rewinds: the
    # fresh94 audit's note)
    rw = {}
    for n, X in (('ref', R), ('ban', B)):
        per = {k: sum(e.get('kind') == 'answer rewind' for e in X[k].get('events') or ()) for k in keys}
        rw[n] = dict(per_answer={str(c): v for c, v in sorted(Counter(per.values()).items())},
                     over_two=sorted(k for k, c in per.items() if c > 2))
    out['answer_rewinds'] = rw
    from tools.igc import code_check as CC
    from tools.igc.suite_score import UNREAD, cruxeval_equal
    fe = {}
    for n, X in (('ref', R), ('ban', B)):
        got = []
        for k in keys:
            x, row = X[k], row_of(X[k])
            text = x.get('text') or ''
            if '</think>' not in text:   # py4f_replay: 'no final reply'
                continue
            bv = CC.box_value(row.get('box'))
            v = CC.code_value(text)
            if bv is UNREAD or v is UNREAD or cruxeval_equal(bv, v):
                continue
            replies = _replies(x, cuts[n])
            thinking, ev, _reply, _miss = replies[-1]
            mine = [s for s in ban_steps(x) if s['reply'] == len(replies) - 1]
            falses = _falses(thinking, ev, mine, row.get('box'), row.get('question') or '', row.get('prefix_step_backs') or ())
            if any(cruxeval_equal(f, v) for f in falses) and not any(s['taken'] for s in mine):
                got.append(k)
        fe[n] = dict(answers=len(got), questions=q(got), ids=got)
    out['false_ended_no_ban_hit'] = fe
    return out


# ---- read-pair: two ban arms on the same bank, seeds and forks (PY4f: py4fta read against py4fal) ------------------------------------

TWO_BANS = {'py4fta': 'py4fal'}   # the new ban arm and the ban arm it is read against (both apply the ban; neither is a reference)


def turn_acts(rec):
    """Every answer-turn act of a record (rewind, close, livelock), with where its window started, in order; the read that fired is
    the `held` counter that grew since the act before (reads_held is cumulative). Shared with py4f_cut.py's read."""
    out, prev = [], Counter()
    for e in rec.get('events') or ():
        if e.get('kind') not in ('answer rewind', 'answer close', 'tool livelock'):
            continue
        held = Counter(e.get('reads_held') or {})
        grew = sorted(k for k in held if held[k] > prev.get(k, 0))
        prev = held
        out.append(dict(kind=e['kind'], at=e.get('at'), cut_tokens=e.get('cut_tokens'), rewind=e.get('rewind'),
                        anchor=e.get('anchor'), answer_start=e.get('answer_start'), before_last_mark=e.get('before_last_mark'),
                        read=grew or None))
    return out


ANCHOR_READ_KINDS = ('answer rewind', 'answer close')   # the events tir4b.Rollout.anchor_fields' fields are merged into


def turned_wrong_anchor_split(ids, B):
    """Read rules addendum A9 (2026-12-16): the right answers of the base (py4fal) turned wrong in the new arm (py4fta), split into
    the stop (the new arm's answer carries an anchor act: an `answer rewind` or `answer close` event whose `before_last_mark` is
    true, the window read from the turn's start before a mark the model wrote in its reply, tir4b.Rollout.anchor_fields; or the act
    cannot be told: a rewind or close without the field, a placeholder with no record, a key not among the records, or a `stuck`
    finish after an answer close, whose ending read writes no event) and the draws (no anchor act: with answers in flight a pair is
    two draws, PB-48). Both lists keep the order of `ids`; the sign test's counts are not touched."""
    stop, draw = [], []
    for k in ids:
        x = B.get(k)
        if x is None or x.get('no_record'):
            stop.append(k)
            continue
        ev = [e for e in x.get('events') or () if e.get('kind') in ANCHOR_READ_KINDS]
        unknown = x.get('finish') == 'stuck' and any(e.get('kind') == 'answer close' for e in ev)
        (stop if unknown or any(e.get('before_last_mark') is not False for e in ev) else draw).append(k)
    return stop, draw


def read_pair(dir_base, dir_new, rows, chains=None):
    """Two ban arms against each other (TWO_BANS: py4fta, the anchor added, against py4fal), on the same bank, forks and seeds: the
    pairs by rule and reader (with the corrected and the length-wrong counts), each arm's own stop list (read_ban run both ways, so
    the stops of a ban arm, a banned box spelling, a banned token taken, an answer close ending on a value proved false, are read on
    each), a right answer of the base turned wrong in the new arm, and every answer-turn act of the new arm with whether its window
    started before the reply's last mark. A loss (a right answer of the base turned wrong) stops only with an anchor act in the new
    arm's answer, else it is listed in right_to_wrong_no_anchor_act (read rules A9, turned_wrong_anchor_split); A6's count as written
    is right_to_wrong_as_written. Ids and counts only. `chains` (dict base / new -> the arm's folders over the attempts):
    the read over a stage's attempts (load_chain, rule d as corrected); None reads the two folders as before."""
    fc = None if chains is None else dict(ref=chains['base'], ban=chains['new'])
    bc = None if chains is None else dict(ref=chains['new'], ban=chains['base'])
    fwd = read_ban(dir_base, dir_new, rows, pairs=TWO_BANS, chains=fc)
    back = read_ban(dir_new, dir_base, rows, pairs={v: k for k, v in TWO_BANS.items()}, chains=bc)
    if not (fwd['arms']['ref'] and fwd['arms']['ban']):
        raise ValueError(f"read-pair needs records that name their arm (fork_arm): {fwd['arms']}")
    ren = lambda d: {('base' if k == 'ref' else 'new' if k == 'ban' else k): v for k, v in d.items()}   # noqa: E731

    def pair_block(b):
        return dict(base=b['ref'], new=b['ban'], new_only=b['ban_only'], base_only=b['ref_only'], p=b['p'],
                    new_only_ids=b['ban_only_ids'], base_only_ids=b['ref_only_ids'])
    ban_side = ('a banned spelling equal to the box value', 'a banned token taken (the bias not honoured)',
                'ban: an answer close that ended on a value proved false')
    if chains is None:
        B = {_key(x): x for x in json.loads((Path(dir_new) / 'records.json').read_text(encoding='utf-8'))}
    else:
        B = load_chain(chains['new'])[0]
        for k in set(fwd['attempts']['unmeasured_pairs']['ids']) | set(fwd['attempts']['not_begun_pairs']['ids']):
            B.pop(k, None)
    stop = {'new': {k: fwd['stop'][k] for k in ban_side}, 'base': {k: back['stop'][k] for k in ban_side}}
    draws, as_written = {}, {}   # A9: a loss with no anchor act is a draw (PB-48); A6's anchor_stop as written, beside
    for name, ids in (('rule', fwd['rule']['ref_only_ids']), ('reader', fwd['reader']['ref_only_ids']),
                      ('rule, length wrong', fwd['length_wrong']['rule']['ref_only_ids']),
                      ('reader, length wrong', fwd['length_wrong']['reader']['ref_only_ids'])):
        stop['new'][f'a right answer of the base turned wrong in the new arm ({name})'], draws[name] = \
            turned_wrong_anchor_split(ids, B)
        as_written[name] = dict(answers=len(ids), questions=len({k.split('#')[0] for k in ids}), ids=list(ids))
    for side, b in (('base', 'ref'), ('new', 'ban')):
        stop[side]['more than 2 answer rewinds'] = fwd['answer_rewinds'][b]['over_two']
        for k, v in fwd['stop'].items():
            if k.startswith(f'{b}: '):
                stop[side][k[len(b) + 2:]] = v
    keys = sorted(B)
    acts = {k: turn_acts(B[k]) for k in keys}
    acted = [k for k in keys if acts[k]]
    extra = {} if chains is None else dict(attempts=dict(base=fwd['attempts']['ref'], new=fwd['attempts']['ban'],
                                                        unmeasured_pairs=fwd['attempts']['unmeasured_pairs'],
                                                        no_record_pairs=ren(fwd['attempts']['no_record_pairs']),
                                                        no_record_with_unmeasured_partner=fwd['attempts']['no_record_with_unmeasured_partner'],
                                                        not_begun_pairs=fwd['attempts']['not_begun_pairs'],
                                                        flag_for_master=fwd['attempts']['flag_for_master']))
    return dict(**extra, arms=dict(base=fwd['arms']['ref'], new=fwd['arms']['ban']), pairs=fwd['pairs'], questions=fwd['questions'],
                only_one_arm=fwd['only_one_arm'], missing_verdicts=ren(fwd['missing_verdicts']),
                rule=pair_block(fwd['rule']), reader=pair_block(fwd['reader']), pass_bound=fwd['pass_bound'],
                corrected=pair_block(fwd['corrected']),
                length_wrong=dict(length_answers=ren(fwd['length_wrong']['length_answers']),
                                  rule=pair_block(fwd['length_wrong']['rule']), reader=pair_block(fwd['length_wrong']['reader'])),
                stop=stop, right_to_wrong_no_anchor_act=draws, right_to_wrong_as_written=as_written,
                bans=dict(base=back['bans'], new=fwd['bans']),
                after_ban=ren(fwd['after_ban']), answer_acts=ren(fwd['answer_acts']), finish=ren(fwd['finish']),
                continuation_tokens=ren(fwd['continuation_tokens']), tokens_and_time=ren(fwd['tokens_and_time']),
                answer_rewinds=ren(fwd['answer_rewinds']),
                returns=ren(fwd['returns']), right_by_class=ren(fwd['right_by_class']),
                false_ended_no_ban_hit=ren(fwd['false_ended_no_ban_hit']), ban_read_unknown=ren(fwd['ban_read_unknown']),
                parting=fwd['parting'],
                new_turn_acts=dict(answers=len(acted), questions=len({k.split('#')[0] for k in acted}),
                                   window_before_last_mark=sorted(k for k in acted if any(a.get('before_last_mark') for a in acts[k])),
                                   by_key={k: acts[k] for k in acted}))


def load_shards(chains):
    """One arm over a sharded stage (scripts/lanta/shard_bank.py: the bank cut in line order, each shard its own fork folder, chain
    and job): `chains` is either one chain (the arm's folder per attempt, load_chain) or a list of chains, one per shard. Each shard's
    chain is read by load_chain's rule d on its own (a hit answer is replaced by its own shard's rerun; the -r3 placeholder is
    per shard); the records, verdicts and cuts are then put together, with the keys of different shards disjoint (a key in two
    shards is refused: shards are slices of one bank). The summary keeps every attempt and lists `shards` (the attempts' folder
    names, per shard). Returns load_chain's five values."""
    if not chains or not isinstance(chains[0], (list, tuple)):
        return load_chain(chains)
    R, V, C, CV = {}, {}, {}, {}
    summ = dict(arm=None, attempts=[], shards=[], sticky={}, unmeasured=[], no_record=[], not_begun=[])
    seen = {}
    for ch in chains:
        r, v, c, cv, s = load_chain(ch)
        name = Path(ch[0]).parent.name
        mine = set(r) | set(s['unmeasured']) | set(s['not_begun']) | {_base_key(k) for k in c}
        for k in mine:
            if k in seen and seen[k] != name:
                raise ValueError(f'{k} in two shards ({seen[k]}, {name}): shards are disjoint slices of one bank')
            seen[k] = name
        if summ['arm'] not in (None, s['arm']):
            raise ValueError(f"one arm over the shards: {summ['arm']} and {s['arm']}")
        summ['arm'] = s['arm']
        R.update(r)
        V.update(v)
        C.update(c)
        CV.update(cv)
        summ['attempts'] += s['attempts']
        summ['shards'].append([Path(d).parent.name for d in ch])
        summ['sticky'].update(s['sticky'])
        for f in ('unmeasured', 'no_record', 'not_begun'):
            summ[f] = sorted(summ[f] + list(s[f]))
    summ['sticky'] = dict(sorted(summ['sticky'].items()))
    return R, V, C, CV, summ


def chain_of(arm_dir, attempts):
    """The arm folder `arm_dir` over the attempt folders `attempts` (fork folders in order, the last holding `arm_dir`), or None."""
    if not attempts:
        return None
    name = Path(arm_dir).name
    if Path(attempts[-1]).resolve() != Path(arm_dir).resolve().parent:
        raise SystemExit(f'the last attempt {attempts[-1]} is not the folder of {arm_dir}')
    return [Path(f) / name for f in attempts]


def cmd_read_pair(a):
    use_tree(a.tree)
    rows = [json.loads(ln) for ln in Path(a.bank).read_text(encoding='utf-8').splitlines() if ln.strip()]
    seed_step_backs(rows, a.work)
    cb, cn = chain_of(a.base, a.base_attempts), chain_of(a.new, a.new_attempts)
    if (cb is None) != (cn is None):
        raise SystemExit('--base-attempts and --new-attempts go together')
    out = dict(base=str(a.base), new=str(a.new), **read_pair(a.base, a.new, rows, None if cb is None else dict(base=cb, new=cn)))
    Path(a.out).write_text(json.dumps(out, indent=1) + '\n', encoding='utf-8')
    print(json.dumps({k: v for k, v in out.items() if k not in ('parting', 'new_turn_acts')}, indent=1))
    flag_line(out)


def cmd_read_ban(a):
    use_tree(a.tree)
    rows = [json.loads(ln) for ln in Path(a.bank).read_text(encoding='utf-8').splitlines() if ln.strip()]
    seed_step_backs(rows, a.work)
    if a.shard:   # one --shard per shard: its fork folders in attempt order; --ref / --ban name the arms (their folder names)
        if a.attempts:
            raise SystemExit('--shard and --attempts do not go together')
        cr = [[Path(f) / Path(a.ref).name for f in s] for s in a.shard]
        cb = [[Path(f) / Path(a.ban).name for f in s] for s in a.shard]
    else:
        cr, cb = chain_of(a.ref, a.attempts), chain_of(a.ban, a.attempts)
    out = dict(ref=str(a.ref), ban=str(a.ban), **read_ban(a.ref, a.ban, rows, chains=None if cr is None else dict(ref=cr, ban=cb)))
    Path(a.out).write_text(json.dumps(out, indent=1) + '\n', encoding='utf-8')
    print(json.dumps({k: v for k, v in out.items() if k not in ('audit', 'parting')}, indent=1))
    flag_line(out)


def flag_line(out):
    """A7 cap_2026_12_15: a mixed pair whose no-record side is the ban arm is brought to the master before anything is recorded; the
    line is printed, the exit code is not changed."""
    flag = (out.get('attempts') or {}).get('flag_for_master') or []
    if flag:
        print(f'FLAG for the master before anything is recorded: {len(flag)} pairs with no record in the ban arm and the reference '
              f'unmeasured or never begun: {flag}', flush=True)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest='cmd', required=True)
    b = sub.add_parser('bank')
    b.add_argument('--tree', required=True)
    b.add_argument('--model', required=True, help='the tokenizer folder')
    b.add_argument('--arm-dirs', nargs='+', required=True)
    b.add_argument('--rows', nargs='+', required=True)
    b.add_argument('--box', required=True, help='box records by row id (modules-cpu/py4/box.json)')
    b.add_argument('--bank', required=True)
    b.add_argument('--out', help='ids and counts')
    b.add_argument('--only', nargs='*', help='keep these id#sample only (a smoke bank)')
    b.add_argument('--must', nargs='*', help='id#sample that must be in the bank')
    b.add_argument('--must-not', nargs='*', help='id#sample that must not be in the bank')
    r = sub.add_parser('run')
    r.add_argument('--tree', required=True)
    r.add_argument('--model', required=True)
    r.add_argument('--server', required=True)
    r.add_argument('--bank', required=True)
    r.add_argument('--out', required=True)
    r.add_argument('--arm', required=True, choices=sorted(ARM_SETS))
    r.add_argument('--samples', type=int, default=2)
    r.add_argument('--live', type=int, default=6)
    r.add_argument('--channel-port', type=int, default=8105)
    r.add_argument('--dry', action='store_true', help='print what would run and stop')
    r.add_argument('--work', help='--code-ban arms on an older bank: the folder of the original records (<chunk>/py4a/records.json)')
    r.add_argument('--keys', help="a dead attempt's rerun: a JSON list of the answer keys (id#sample) to run, no other (py4f_dead.py)")
    d = sub.add_parser('read')
    d.add_argument('--tree', required=True)
    d.add_argument('--bank', required=True)
    d.add_argument('--py4a', required=True)
    d.add_argument('--py4d', required=True)
    d.add_argument('--out', required=True)
    e = sub.add_parser('read-ban', help='a ban arm (py4e, py4de, py4eal, py4fal) against its reference at the ban cadence '
                                        '(py4e-ref, py4de-ref, py4eal-ref, py4fal-ref)')
    e.add_argument('--tree', required=True)
    e.add_argument('--bank', required=True)
    e.add_argument('--work', help='the folder of the original records, for a bank built before prefix_step_backs')
    e.add_argument('--ref', required=True)
    e.add_argument('--ban', required=True)
    e.add_argument('--out', required=True)
    e.add_argument('--attempts', nargs='+', help="the stage's fork folders in attempt order (fork-<bank>, -r2, -r3), the last holding "
                                               "--ref and --ban: the read over the attempts (rule d as corrected, py4f_dead.py's dead.json)")
    e.add_argument('--shard', action='append', nargs='+', help="one shard's fork folders in attempt order (fork-<bank>-cNN, -r2, -r3); "
                                                               "repeated, one per shard: the whole bank read over its shards (load_shards); "
                                                               "--ref and --ban then name the arms by their folder names")
    t = sub.add_parser('read-pair', help='two ban arms against each other on the same bank and seeds (TWO_BANS: py4fta against '
                                         'py4fal)')
    t.add_argument('--tree', required=True)
    t.add_argument('--bank', required=True)
    t.add_argument('--work', help='the folder of the original records, for a bank built before prefix_step_backs')
    t.add_argument('--base', required=True, help='the base ban arm folder (py4fal)')
    t.add_argument('--new', required=True, help='the new ban arm folder (py4fta)')
    t.add_argument('--out', required=True)
    t.add_argument('--base-attempts', nargs='+', help="the base pair's fork folders in attempt order, the last holding --base")
    t.add_argument('--new-attempts', nargs='+', help="the new pair's fork folders in attempt order, the last holding --new")
    m = sub.add_parser('missing')
    m.add_argument('dir')
    a = p.parse_args(argv)
    return {'bank': cmd_bank, 'run': cmd_run, 'read': cmd_read, 'read-ban': cmd_read_ban, 'read-pair': cmd_read_pair,
            'missing': cmd_missing}[a.cmd](a)


if __name__ == '__main__':
    main()
