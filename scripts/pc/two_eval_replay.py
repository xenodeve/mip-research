"""two_eval_replay.py: master plan I9 (--two-evaluators) replayed on the stored answers, CPU only. Simulation, no engine.

Part 1, the stored puts: every event in results/**/records.json with `expr` and `value` (the values software put or steered, as
value_audit2 reads them) is given to the guard's check (tools/igc/second_eval.confirm): agree, differ, or not read. Under the lenient
policy a value is refused only on `differ`; under the strict one also on `not read`. Each refusal is listed with the text around it
and what today's first readers (mathexpr, exactexpr) give for the same expression. The time of each check is measured.

Part 2, the planner on the stored answers (as scripts/pc/plan_parity.py: results/token-channel dev1, dev2, miss1, arms a and b; each
run's own arm.json): the Planner at the start and at every `=` / `\\approx` token of the thinking the model wrote, once with the flag
off, once with --two-evaluators (lenient) and once with --two-evaluators strict. Every plan that the flag removes is listed with the
guard's reason; a plan that differs in any other way would be a fault (the flag only refuses).

Build of the records: 4B NVFP4 W4A8 · llama.cpp(+MIP) · PC layer (token-channel, development rows) and the arithmetic-mode records
(pc4-base, pc9-handoff; same build).

python scripts/pc/two_eval_replay.py [--out FILE] [--part 1|2|both] [--gguf PATH]
"""
import argparse
import inspect
import json
import statistics
import sys
import time
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(1, str(Path(__file__).resolve().parent))
from tools.igc.second_eval import confirm  # noqa: E402
from value_audit2 import context, current  # noqa: E402

RUNS = [(d, a) for d in ('dev1', 'dev2', 'miss1') for a in ('a', 'b')]


def how_of(e):
    return 'approx' if 'approx' in (e.get('what') or e.get('kind') or '') else 'value'


def part1(say):
    total, reasons, ms = Counter(), Counter(), []
    refused = []
    for f in sorted(ROOT.glob('results/**/records.json')):
        rel = f.relative_to(ROOT).as_posix()
        c = Counter()
        for r in json.loads(f.read_text(encoding='utf-8')):
            # --question-value records the `=` reader's whole value with the question's value in its place (expr: the model's copy;
            # value: the question's). Live, the guard reads the two apart: the `=` reader's value of the copy (`copied`), then the
            # question's value of the question's expression (its own `question value` event, read below like any other)
            qv = {e.get('at'): e for e in r.get('events') or [] if e.get('kind') == 'question value'}
            for e in r.get('events') or []:
                if 'expr' not in e or 'value' not in e:
                    continue
                c['events'] += 1
                value = e['value']
                if e.get('whole') and e.get('at') in qv and qv[e['at']].get('copied') is not None:
                    value = qv[e['at']]['copied']
                    c['~read apart (question value)'] += 1
                t0 = time.perf_counter()
                verdict, detail = confirm(e['expr'], value, how_of(e))
                ms.append((time.perf_counter() - t0) * 1000)
                c[verdict] += 1
                if verdict == 'not read':
                    reasons[detail] += 1
                if verdict != 'agree':
                    refused.append((verdict, rel, r, e, detail))
        total.update(c)
        say(f"{rel}: events {c['events']}, agree {c['agree']}, differ {c['differ']}, not read {c['not read']}; "
            f"refused lenient {c['differ']}, strict {c['differ'] + c['not read']}"
            + (f"; {c['~read apart (question value)']} whole values read apart from the question's"
               if c['~read apart (question value)'] else ''))
    say(f"TOTAL: events {total['events']}, agree {total['agree']}, differ {total['differ']}, not read {total['not read']}; "
        f"refused: lenient {total['differ']}, strict {total['differ'] + total['not read']}")
    say('not read, by reason: ' + ', '.join(f'{k} {v}' for k, v in reasons.most_common()))
    ms.sort()
    say(f'time of one check (ms, this PC, CPU): mean {statistics.mean(ms):.3f}, median {statistics.median(ms):.3f}, '
        f'p99 {ms[int(len(ms) * 0.99)]:.3f}, max {ms[-1]:.3f}')
    say('')
    for verdict in ('differ', 'not read'):
        rows = [x for x in refused if x[0] == verdict]
        say(f"{len(rows)} refused as `{verdict}` ({'both policies' if verdict == 'differ' else 'strict only'}):")
        for _, rel, r, e, detail in rows:
            say(f"- {rel} {r['id']}#{r.get('sample')} (answer {'right' if r.get('right') else 'wrong'}) {e['kind']}"
                + (f" ({e.get('what')})" if e.get('what') else '') + f" at {e.get('at')}: `{e['expr']}` = {e['value']!r}; "
                f"second evaluator: {detail}; today: {current(e['expr'])}")
            if verdict == 'differ':
                say(f"    text: ...{context(r.get('text') or '', e['expr'], e['value'])}...")
        say('')


def part2(say, gguf):
    from tools.igc import tir4b
    from tools.igc.mip_planner import Planner
    from tools.igc.token_trie import vocab_pieces
    import gguf_tok
    tok, how = gguf_tok.load(gguf=gguf)
    ids = tir4b.Ids(tok, [tok.convert_tokens_to_ids('<|endoftext|>')])
    pieces = vocab_pieces(tok)
    takes = set(inspect.signature(tir4b.Arm.__init__).parameters) - {'self'}
    say(f'# part 2, the planner; tokenizer: {how}')
    n = Counter()
    for d, arm_name in RUNS:
        run = ROOT / 'results' / 'token-channel' / d / arm_name
        armj = json.loads((run / 'arm.json').read_text(encoding='utf-8'))
        for line in (run / 'ids.jsonl').read_text(encoding='utf-8').splitlines():
            if not line.strip():
                continue
            x = json.loads(line)
            prompt = tok.decode(x['prompt_ids'])
            question = prompt.split('<|im_start|>user\n')[-1].split('<|im_end|>')[0]
            row = dict(id=x['id'], suite='arith', question=question, answer='')
            out_ids, spans = x['out_ids'], x.get('spans') or []
            inside = set()
            for s, e, _ in spans:
                inside.update(range(s, e))
            plans = {}
            for policy in (None, 'lenient', 'strict'):
                arm = tir4b.Arm(**{k: v for k, v in armj.items() if k in takes}, two_evaluators=policy)
                r = tir4b.Rollout(row, x['sample'], x['prompt_ids'], arm, ids, tok, seed=1)
                p = Planner(r, pieces)
                got = [('start', p.at_start(question))]
                for i, t in enumerate(out_ids):
                    if t == ids.think_close:
                        break
                    if i in inside or t not in (ids.equals | ids.approx):
                        continue
                    r.out = out_ids[:i + 1]
                    r.spans = [[s, e, k] for s, e, k in spans if e <= i + 1]
                    got.append((i, p.on_trigger(r.text(), 'think')))
                plans[policy] = (got, [ev for ev in r.events if ev.get('kind') == 'two evaluators refused'], r.dcount)
            tag = f"{d}/{arm_name} {x['id']}#{x['sample']}"
            off = plans[None][0]
            for policy in ('lenient', 'strict'):
                on, refusals, _ = plans[policy]
                keys_off = [k for k, _ in off]
                keys_on = [k for k, _ in on]
                if keys_off != keys_on:
                    n[f'{policy}: asks differ (fault)'] += 1
                    say(f'{tag} {policy}: the asks differ (fault)')
                    continue
                for (k, a), (_, b) in zip(off, on):
                    if a is not None:
                        n['plans off'] += policy == 'lenient'
                    if a is None and b is None:
                        continue
                    if a is not None and b is None:
                        n[f'{policy}: plan removed'] += 1
                        why = next((ev for ev in refusals if ev.get('read') == (a.expr or '')[:200]), None)
                        say(f"{tag} {policy} at {k}: removed {a.kind} `{a.expr}` = {a.value!r}"
                            + (f" ({why['verdict']}: {why['second']})" if why else ''))
                    elif a is None or a.text != b.text or a.kind != b.kind or a.value != b.value:
                        n[f'{policy}: plan changed (fault)'] += 1
                        say(f'{tag} {policy} at {k}: plan changed (fault): {a} -> {b}')
                    else:
                        n[f'{policy}: plan kept'] += 1
    say('# ' + ', '.join(f'{k} {v}' for k, v in sorted(n.items())))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out')
    ap.add_argument('--part', default='both', choices=('1', '2', 'both'))
    ap.add_argument('--gguf', default='D:/models/qwen36/Qwen3.6-35B-A3B-NVFP4.gguf')
    a = ap.parse_args()
    lines = []
    say = lines.append
    if a.part in ('1', 'both'):
        part1(say)
    if a.part in ('2', 'both'):
        part2(say, a.gguf)
    out = '\n'.join(lines)
    print(out)
    if a.out:
        Path(a.out).write_text(out + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
