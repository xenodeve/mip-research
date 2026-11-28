"""Paired fork-test probe harness for Stage 3: continue pre-seeded rollouts from exact trigger or </think> prefixes.

Reuses tools.igc.tir4b (Rollout, drive_http, post_waiting, seed_of, Ids) and tools.igc.select_rows.right,
emitting records.json, ids.jsonl, and report.json compatible with tools.igc.answer_check.
"""
import argparse
import inspect
import json
import time
import urllib.request
from pathlib import Path

from tools.igc import tir4b
from tools.igc.select_rows import right

_ARM_PARAMS = frozenset(inspect.signature(tir4b.Arm.__init__).parameters) - {'self'}
_WRONG_PATH_KIND = {'check': 'wrong path (check)', 'fact': 'wrong path (fact)', 'sentence': 'wrong path (sentence)'}


def build_arm(base_kw, kind, arm_name):
    """Return a clean tir4b.Arm configured for base or treat of `kind` (`factor_fact`, `answer_rewind`, or `loop_trim`)."""
    kw = {k: v for k, v in (base_kw or {}).items() if k in _ARM_PARAMS and v is not None}
    kw['channel'] = False
    if kind == 'factor_fact':
        kw['factor_fact'] = arm_name == 'treat'
        kw['answer_rewind'] = 0
        kw['loop_trim'] = False
    elif kind == 'answer_rewind':
        kw['answer_close'] = True
        kw['answer_rewind'] = 2 if arm_name == 'treat' else 0
        kw['loop_trim'] = False
    elif kind == 'loop_trim':
        kw['loop_close'] = True
        kw['answer_close'] = True
        kw['answer_rewind'] = 0
        kw['loop_trim'] = arm_name == 'treat'
    elif kind in ('verified_close', 'wrong_path'):
        # the fork bank of 2026-11-26 (B, C): the act is applied once at the cut as text (no channel on the fork VM, as stage 3);
        # the rest of the answer runs under the stored arm's own flags with the loop close and the answer close, in every arm
        kw['loop_close'] = True
        kw['answer_close'] = True
        for k in ('verified_candidate_close', 'wrong_path', 'sandbox_open', 'closed_equation', 'algorithm_track', 'closing_line'):
            kw.pop(k, None)
    else:
        raise ValueError(f'unknown fork kind: {kind}')
    return tir4b.Arm(**kw)


def row_allowed(row):
    """(True, form) when every act arm of the fork row may act under the trust gate (the same questions build_rollout asks: B's
    `close` and `write` on the bare value, C's `wrong_path` on the line's form or the candidate); (True, '') for a kind with no act
    of the gate; (False, why) otherwise. The bank (scripts/pc/fork_bank_1126.py) and the session's upload check
    (scripts/pc/session3_uploads.check_forks) list no row this refuses (round 4, J2)."""
    from tools.igc import trust_gate
    kind, act, q = row.get('fork_kind') or row.get('kind'), row.get('act') or {}, row.get('question') or ''
    if kind == 'verified_close':
        value = trust_gate.written_value(act.get('value', ''))
        for a in ('close', 'write'):
            ok, why = trust_gate.act_allowed(a, q, value)
            if not ok:
                return False, f'{a}: {why}'
        return True, why
    if kind == 'wrong_path':
        if 'unit' in act:
            return trust_gate.act_allowed('wrong_path', q, str(act['unit']), line_form='closed line decomposition')
        return trust_gate.act_allowed('wrong_path', q, str(act.get('value') or ''))
    return True, ''


def build_rollout(row, sample, seed, arm_name, kind, ids, tok):
    """Construct a pre-seeded Rollout at the fork prefix for `arm_name` in {'base', 'treat'}."""
    arm = build_arm(row.get('arm_kw'), kind, arm_name)
    r = tir4b.Rollout(row, sample, list(row['prompt_ids']), arm, ids, tok, seed, thinking=True)
    if kind == 'loop_trim' and arm_name == 'treat':
        prefix_ids = list(row['treat_prefix_ids'])
        raw_spans = row.get('treat_prefix_spans', [])
    else:
        prefix_ids = list(row['prefix_ids'])
        raw_spans = row.get('prefix_spans', [])
    n_pre = len(prefix_ids)
    r.out = prefix_ids
    r.spans = [list(sp) for sp in raw_spans if sp[0] < n_pre]
    r.thought = n_pre
    r.quote_scan = n_pre
    r.checked = n_pre
    r.factor_scan = n_pre
    if kind == 'factor_fact':
        if arm_name == 'treat':
            r.inject(f"{row['fact']}\n", 'factor fact')
            r.factored_nums.add(int(row['num']))
            r.factor_scan = len(r.out)
            r.checked = len(r.out)
            r.quote_scan = len(r.out)
    elif kind in ('answer_rewind', 'loop_trim'):
        r.phase = 'answer'
        r.loop_floor = n_pre
    elif kind == 'verified_close':
        # B: the prefix ends after the line where the stated candidate was checked true and the whole answer; treat closes the
        # thinking there (the act writes no value), base thinks on. Every act goes through the live chokepoint (round 4, J2):
        # Rollout.gate asks trust_gate.act_allowed(act, question, value) and licenses the put; a refused act raises ValueError (the bank lists only rows
        # the gate allows: scripts/pc/fork_bank_1126.py)
        r.loop_floor = n_pre
        if arm_name in ('treat', 'write'):
            from tools.igc.trust_gate import written_value
            value = written_value((row.get('act') or {}).get('value', ''))   # the bare value: boxed once by the write (J2)
            if not r.gate('close', 'verified candidate close', value):
                raise ValueError(f'fork {arm_name} refused by the trust gate: {r.events[-1].get("why")}')
            text = tok.decode(prefix_ids[-3:]) if prefix_ids else ''
            r.inject(tir4b.CLOSE if text.endswith('\n') else tir4b.LOOP_CLOSE, 'verified candidate close')
            r.events[-1].update(value=value)
            r.phase = 'answer'
            if arm_name == 'write':
                # --system-route (b), the developer 2026-11-26: the verified value is written as the final answer as the model wrote
                # it, by the live route's own path (the gate's `write`, the second evaluator on every check, then write_final)
                checks = r.verified_write_checks(value)
                if checks is None or not all(r.final_write_ok('system route (b)', e, v, how, candidate=value) for e, v, how in checks):
                    raise ValueError(f'fork write refused by the trust gate or the second evaluator: {r.events[-1:]}')
                r.write_final(f'The final answer is $\\boxed{{{value}}}$.', 'verified close', value=value,
                              sub='model_verified_value', via='route')
    elif kind == 'wrong_path':
        # C: the prefix ends at the start of the false line; fact / reason put the fact line (and the fixed sentence) there, base
        # lets the model write on (it may write the false line again). The step back is an act: through the chokepoint (J2)
        r.loop_floor = n_pre
        if arm_name in ('check', 'fact', 'sentence'):
            from tools.igc.candidate_check import WRONG_PATH_SENTENCE
            act = row.get('act') or {}
            what = _WRONG_PATH_KIND[arm_name]
            ok = (r.gate('wrong_path', what, str(act['unit']), line_form='closed line decomposition') if 'unit' in act else
                  r.gate('wrong_path', what, str(act.get('value') or '')))
            if not ok:
                raise ValueError(f'fork {arm_name} refused by the trust gate: {r.events[-1].get("why")}')
            line = (act['check'] if arm_name == 'check' else
                    act['fact'] + ('\n' + WRONG_PATH_SENTENCE if arm_name == 'sentence' else '') + '\n')
            r.inject(line, what)
            r.checked = r.quote_scan = r.factor_scan = len(r.out)
    r._fork_prefix_len = n_pre
    r._fork_row = row
    return r


def fork_record(r):
    """Build one output record dict extending tir4b.Rollout.record with fork metadata."""
    rec = r.record(right)
    row = r._fork_row
    n_pre = r._fork_prefix_len
    rec.update(
        orig_key=row.get('orig_key'),
        fork_kind=row.get('fork_kind'),
        fork_prefix_tokens=n_pre,
        continuation_tokens=len(r.out) - n_pre,
        orig_right=row.get('orig_right'),
        orig_api_verdict=row.get('api_verdict'),
        orig_tokens=row.get('orig_tokens'),
    )
    return rec


def run_forks(rows, args, tok, ids, post):
    """Drive pre-seeded Rollouts over `post` and persist arm.json, records.json, ids.jsonl, report.json."""
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    if not ids.same_lines:
        raise SystemExit(f'line ends {sorted(ids.lines)} do not match expected {{198, 271}}')

    rollouts = [
        build_rollout(row, k, tir4b.seed_of(args.seed, row['id'], k), args.arm, args.kind, ids, tok)
        for row in rows
        for k in range(args.samples)
    ]

    (out / 'arm.json').write_text(json.dumps(dict(
        vars(args), context=tir4b.CONTEXT, sampling=tir4b.SAMPLING,
        think_close=ids.think_close, ends=sorted(ids.ends), lines=sorted(ids.lines),
    ), default=str), encoding='utf-8')

    began = time.monotonic()
    written = [0, 0.0]

    def save(last=False):
        done = [r for r in rollouts if r.finish]
        if len(done) == written[0] or (not last and time.monotonic() - written[1] < 30):
            return
        written[0], written[1] = len(done), time.monotonic()
        records = [fork_record(r) for r in done]
        (out / 'records.json').write_text(json.dumps(records, ensure_ascii=False), encoding='utf-8')
        with open(out / 'ids.jsonl', 'w', encoding='utf-8') as f:
            for r in done:
                f.write(json.dumps(dict(
                    id=r.row['id'], sample=r.sample, prompt_ids=r.prompt, out_ids=r.out, spans=r.spans
                )) + '\n')
        print(f'{len(done)}/{len(rollouts)} done, {sum(x["right"] for x in records)} right, {round(time.monotonic() - began)} s', flush=True)

    tir4b.drive_http(post, tok, ids, rollouts, lambda: None, live_most=args.live, on_round=save)
    save(last=True)
    records = [fork_record(r) for r in rollouts]
    report = dict(
        kind=args.kind, arm=args.arm, rows=len(rows), samples=args.samples,
        answers=len(records), right=sum(r['right'] for r in records),
        tokens=sum(r['tokens'] for r in records),
        continuation_tokens=sum(r['continuation_tokens'] for r in records),
        seconds=round(time.monotonic() - began, 1),
        finish={f: sum(r['finish'] == f for r in records) for f in sorted({r['finish'] for r in records})},
    )
    (out / 'report.json').write_text(json.dumps(report), encoding='utf-8')
    return records, report


def _make_http_post(server_url):
    url = server_url.rstrip('/') + '/completion'

    def send(body):
        req = urllib.request.Request(url, data=json.dumps(body).encode('utf-8'),
                                     headers={'Content-Type': 'application/json'})
        with urllib.request.urlopen(req, timeout=3600) as reply:
            return json.loads(reply.read().decode('utf-8'))

    return lambda body: tir4b.post_waiting(send, body)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--model', required=True)
    p.add_argument('--server', required=True)
    p.add_argument('--forks', required=True, help='path to fork_stage3.jsonl')
    p.add_argument('--out', required=True)
    p.add_argument('--arm', required=True, choices=('base', 'treat', 'write', 'check', 'fact', 'sentence'))
    p.add_argument('--kind', required=True, choices=('factor_fact', 'answer_rewind', 'loop_trim', 'verified_close', 'wrong_path'))
    p.add_argument('--samples', type=int, default=2)
    p.add_argument('--seed', type=int, default=1)
    p.add_argument('--live', type=int, default=4)
    args = p.parse_args(argv)

    from transformers import AutoTokenizer, GenerationConfig
    all_rows = [json.loads(ln) for ln in Path(args.forks).read_text(encoding='utf-8').splitlines() if ln.strip()]
    rows = [r for r in all_rows if r.get('fork_kind') == args.kind]
    if not rows:
        raise SystemExit(f'no rows with fork_kind={args.kind} in {args.forks}')
    tok = AutoTokenizer.from_pretrained(args.model)
    ids = tir4b.Ids(tok, tir4b.eos_ids(args.model, tok, GenerationConfig))
    run_forks(rows, args, tok, ids, _make_http_post(args.server))


if __name__ == '__main__':
    main()
