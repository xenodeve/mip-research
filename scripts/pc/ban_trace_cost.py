"""ban_trace_cost.py (PB-46 (p)): the cost of the ban trace's key hashes (py4d_fork BAN_TRACE_KEYS) at 52 values proved false, the
count the slow answer of LANTA job 6810794 reached (PB-46 (l)). CPU only, no engine.

ban_text_gate.py's replay style: ForkRollouts of this repository's runner on a tree's tools (`--tree`, as `py4d_fork.py run --tree`;
default this repository), stepped through a reply as the channel steps it (channel_code_ban_step at every token, the request's ids so
far). The case is made here, not read from a set: the test record of tools/test_code_check (box 'bca'), a thinking that states 52
values proved false ('cab' + a run of 'x' + a two-digit number, so the answer line's slot is 'on' all 52 for the length of the run),
then `</think>` and an answer line that writes the common prefix one token at a time. Three arms, a new rollout per repetition (its
ban walks from nothing), interleaved: the trace off; on with BAN_TRACE_KEYS False; on with the keys. The ban steps' (armed, ids) must
be equal in all three. Reported: the walked steps' time per arm (median, mean) and the keys' cost (on with keys minus on without),
per step and as a share of the step, paired by (repetition, step) with its quartiles; one warm-up
rollout first, not recorded. Prints counts and times only. argv: --tok DIR [--tree DIR] [--reps N] [--run N] [--out JSON]"""
import argparse
import importlib.util
import json
import statistics as st
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
VALUES = 52   # PB-46 (l): nf reached 52 in py2gen-58#3 (job 6810794)


class _Tok:
    """The tokenizer behind a thin proxy (the trace's decode wrapper goes on this object only)."""
    def __init__(self, tok):
        self._t = tok

    def __getattr__(self, name):
        return getattr(self._t, name)

    def __len__(self):
        return len(self._t)


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument('--tok', required=True)
    p.add_argument('--tree', default=str(ROOT))
    p.add_argument('--reps', type=int, default=5)
    p.add_argument('--run', type=int, default=24, help="length of the run of 'x' the values share")
    p.add_argument('--out')
    a = p.parse_args(argv)
    spec = importlib.util.spec_from_file_location('py4d_fork_main', str(ROOT / 'scripts' / 'pc' / 'py4d_fork.py'))
    F = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(F)
    where = F.use_tree(a.tree)
    sys.path.insert(1, str(ROOT))   # tools.test_* from this repository (the record and the row; the tree's own tools come first)
    from transformers import AutoTokenizer, GenerationConfig
    from tools.igc import code_check as CC, tir4b as T
    from tools.test_code_check import record, row
    tok = AutoTokenizer.from_pretrained(a.tok)
    tok_on = _Tok(tok)
    ids = T.Ids(tok, T.eos_ids(a.tok, tok, GenerationConfig))
    F.install_ban_trace(CC, tok_on)
    run = 'x' * a.run
    thinking = ''.join(f"So f('abc', 1) == 'cab{run}{i:02d}'.\n" for i in range(VALUES))
    reply = tok.encode(f"\n\n[ANSWER]\nassert f('abc', 1) == 'cab{run}", add_special_tokens=False)
    tmp = Path(tempfile.mkdtemp())
    cls = F.fork_rollout_class(cadence=False)
    t = {'off': [], 'on_nokeys': [], 'on_keys': []}
    walked_n, nf, results, keys_per_step = 0, None, {}, []

    def one(arm_name, rep):
        r_row = row()
        arm = T.Arm(code_ban_read=True, channel=True)
        arm.code_box = {r_row['id']: record()}
        r = cls(r_row, 0, [1, 2, 3], arm, ids, tok if arm_name == 'off' else tok_on, seed=1)
        r._channel_post_think_ban = True
        r.code_ban_carry = False   # the frozen tree's path (no cache): the keys from the walk's own calls
        r.take(tok.encode(thinking, add_special_tokens=False) + [ids.think_close])
        tr = None
        if arm_name != 'off':
            tr = F.BanTrace(tmp / f'{arm_name}-{rep}.jsonl', every=10 ** 6, seconds=10 ** 6)
            r._ban_trace = tr
        F.BAN_TRACE_KEYS = arm_name == 'on_keys'
        got = []
        for k in range(1, len(reply) + 1):
            req = reply[:k]
            t0 = time.perf_counter()
            g = r.channel_code_ban_step(req, req, base=len(r.out))
            ms = (time.perf_counter() - t0) * 1e3
            r._channel_ban_pending = None
            cb = getattr(r, '_code_ban', None)
            got.append((g[0], sorted(g[1]), bool(cb is not None and cb.__dict__.get('_walked'))))
            if got[-1][2] and rep >= 0:
                t[arm_name].append(ms)
                paired.setdefault((rep, k), {})[arm_name] = ms
        if tr is not None:
            tr.close()
            if arm_name == 'on_keys':
                for x in map(json.loads, tr.path.read_text(encoding='utf-8').splitlines()):
                    if x['kh']:
                        keys_per_step.append(len(x['kh']))
        return got, (len(cb.false_v) if cb is not None else None)

    paired = {}
    one('off', -1)   # warm-up, not recorded: the vocabulary's trie and the first walk's caches built here, not inside an arm
    for rep in range(a.reps):
        for arm_name in (('off', 'on_nokeys', 'on_keys') if rep % 2 == 0 else ('on_keys', 'on_nokeys', 'off')):
            got, nf = one(arm_name, rep)
            prev = results.setdefault(arm_name, got)
            if prev != got:
                results['DIFFERENT'] = results.get('DIFFERENT', 0) + 1
    same = all(results[x] == results['off'] for x in ('on_nokeys', 'on_keys'))
    F.BAN_TRACE_KEYS = True

    def summ(v):
        return dict(n=len(v), median=round(st.median(v), 2), mean=round(st.mean(v), 2)) if v else None
    res = dict(tree=str(Path(a.tree).resolve()), tir4b=str(where), values_proved_false=nf, reply_tokens=len(reply), reps=a.reps,
               walked_steps_per_rep=sum(x[2] for x in results['off']), keys_per_walked_step=summ(keys_per_step),
               steps_equal_across_arms=same and 'DIFFERENT' not in results,
               ms=dict((k, summ(v)) for k, v in t.items()))
    diffs = sorted(v['on_keys'] - v['on_nokeys'] for v in paired.values() if 'on_keys' in v and 'on_nokeys' in v)
    if diffs:   # the same step of the same repetition, the two trace arms: the keys' cost with its spread
        q = lambda f: round(diffs[min(len(diffs) - 1, int(f * len(diffs)))], 3)
        res['keys_cost_paired_ms'] = dict(n=len(diffs), p25=q(.25), median=q(.5), p75=q(.75))
        base = sorted(v['on_nokeys'] for v in paired.values() if 'on_nokeys' in v)
        res['keys_cost_paired_share_of_step'] = round(q(.5) / base[len(base) // 2], 4)
    if t['on_keys'] and t['on_nokeys']:
        d = st.median(t['on_keys']) - st.median(t['on_nokeys'])
        res['keys_cost_ms_median'] = round(d, 3)
        res['keys_cost_share_of_step'] = round(d / st.median(t['on_nokeys']), 4)
    # the hashing alone, on the step's own work: VALUES keys of the reply's longest slot text (the hook's sha1 of each key's repr)
    s_text = CC.slot_of(tok.decode(reply))[1]
    vals = [f'cab{run}{i:02d}' for i in range(VALUES)]
    t0 = time.perf_counter()
    for _ in range(200):
        for v in vals:
            F.key_hash((1, 'line', s_text, 900, F._vkey(v), F._vkey('bca')))
    res['keys_cost_direct_ms_per_step'] = round((time.perf_counter() - t0) * 1e3 / 200, 4)
    res['slot_len_for_direct'] = len(s_text)
    print(json.dumps(res), flush=True)
    if a.out:
        Path(a.out).write_text(json.dumps(res, indent=1), encoding='utf-8')
    return 0 if res['steps_equal_across_arms'] else 1


if __name__ == '__main__':
    sys.exit(main())
