"""mkplan_bed4.py: the plans of bed 4's Colab first passes, two sessions at once on two accounts (the developer, 2026-11-29: "split the Colab
work into two sessions, on accounts a and d, to go faster"; the L4, by the card smoke of 2026-11-27: 3.95 CU per million tokens against
the A100's 9.12). The PC layer runs FP-a and FP-b meanwhile (AGENTS.md: what this machine can run is run here first); these are the
stages the plan puts on a VM. Label of every answer: 4B NVFP4 W4A8 · llama.cpp+MIP · Colab L4.

  python scripts/colab/mkplan_bed4.py --bundle FILE --rows DIR --local DIR [--out DIR]

Writes OUT/plan-a.json and OUT/plan-d.json for scripts/colab/session_driver.py (run each with its account's HOME). Each session: a setup
stage (the bundle unpacked, the MIP build of setup_l4.sh with the bundle's patch, the GGUF and tokenizer from Hugging Face), a smoke on one
row (5-10 minutes: the server and the channel live, the arm's acts recorded), then its first passes, cheapest first, each only if the one
before passed (vm_stages.py). The arms and their flags are smoke_l4.arm_table()'s (`stack`, `control`), through
run_sandbox_available.sh with CHANNEL=1 (the record-only channel set on every arm, scores by --exact-score).

  session a: FP-d `dm_div_big` 80 rows x 2 seeds, arm `stack` (the stack's misses there are what the stack-base points need)
  session d: FP-c (MATH-500 L3-L4, 97 x 2, `control`), FP-e (`gcd_composed`, `div_remainder_composed`, 60 x 2, `control`),
             FP-d `simplify_surd` + `swr_p_sequence` (30 x 2, `stack`)
Token estimates: the plan's family means (per-arm bed plan, section 6) x 1.35, FP-a's live answers on 2026-11-29 having run that much
longer than the means (median 9.5k against 7.3k on `mixed_longer`, 15.4k against 10.9k on `mul_div_longer`, PC layer).
"""
import argparse
import json
from pathlib import Path

L4_TOK_S = 163.7          # the card smoke, Colab L4 at 36 in flight (session-3 plan, 0b)
L4_CU_H = 2.33            # the same smoke's rate
INFLIGHT = 36             # the L4's measured most (72 did not start)
SETUP_MIN = 15            # setup_l4.sh with the MIP build and the GGUF conversion (session 3: about 11 minutes; margin)
LONGER = 1.35             # FP-a's live lengths against the plan's means (above)
MEANS = {'dm_div_big': 17.2e3, 'dm_simplify_surd': 22.3e3, 'dm_swr_p_sequence': 8.2e3,   # per-arm bed plan, section 6
         'dm_gcd_composed': 7.5e3, 'dm_div_remainder_composed': 7.5e3, 'math500-l3l4': 5e3}

SESSIONS = {
    'a': [('fpd-divbig', 'stack', ['fp_d-dm_div_big'], 'dm_div_big')],
    'd': [('fpc', 'control', ['fp_c-math500-l3l4'], 'math500-l3l4'),
          ('fpe', 'control', ['fp_e-dm_gcd_composed', 'fp_e-dm_div_remainder_composed'], 'dm_gcd_composed'),
          ('fpd-surd-swr', 'stack', ['fp_d-dm_simplify_surd', 'fp_d-dm_swr_p_sequence'], None)],
}
SAMPLES = 2


def rows_of(rows_dir, names):
    out = []
    for n in names:
        out += [json.loads(l) for l in (Path(rows_dir) / f'{n}.jsonl').read_text(encoding='utf-8').splitlines() if l.strip()]
    return out


def tokens(rows, mean_key):
    if mean_key:
        return len(rows) * SAMPLES * MEANS[mean_key] * LONGER
    return sum(MEANS[r['group']] for r in rows) * SAMPLES * LONGER


def stage_cmd(arm, rows_vm, out, samples, inflight):
    return (f'cd /content/mip-research && ARMS={arm} MODE=main ROWS={rows_vm} SAMPLES={samples} CHANNEL=1 INFLIGHT={inflight} '
            f'OUT={out} bash scripts/colab/run_sandbox_available.sh')


def plan(name, rows_dir, bundle, local):
    uploads = [[str(bundle), '/content/bundle.tar.gz']]
    stages = [dict(name='setup', setup=True, out='/content/setup_out', budget_min=40,
                   cmd='mkdir -p /content/mip-research /content/setup_out && tar -xzf /content/bundle.tar.gz -C /content/mip-research && '
                       'SKIP_STOCK=1 MIP_PATCH=/content/mip-research/third_party/llama.cpp/mip-channel.patch '
                       'bash /content/mip-research/scripts/colab/setup_l4.sh 2>&1 | tee /content/setup_out/setup.log')]
    total, report = 0.0, []
    first = True
    for stage, arm, names, mean_key in SESSIONS[name]:
        rows = rows_of(rows_dir, names)
        merged = Path(local) / f'rows-{stage}.jsonl'
        merged.parent.mkdir(parents=True, exist_ok=True)
        merged.write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in rows), encoding='utf-8')
        uploads.append([str(merged), f'/content/rows-{stage}.jsonl'])   # flat: an upload makes no folder
        if first:   # the smoke: the session's first stage's arm on its first row, one seed, one in flight
            smoke = Path(local) / 'rows-smoke.jsonl'
            smoke.write_text(json.dumps(rows[0], ensure_ascii=False) + '\n', encoding='utf-8')
            uploads.append([str(smoke), '/content/rows-smoke.jsonl'])
            stages.append(dict(name='smoke', out='/content/smoke_out', budget_min=12,
                               cmd=stage_cmd(arm, '/content/rows-smoke.jsonl', '/content/smoke_out', 1, 1)))
            first = False
        tok = tokens(rows, mean_key)
        minutes = tok / L4_TOK_S / 60
        total += tok
        stages.append(dict(name=stage, out=f'/content/{stage}_out', budget_min=int(minutes * 1.5) + 20,
                           cmd=stage_cmd(arm, f'/content/rows-{stage}.jsonl', f'/content/{stage}_out', SAMPLES, INFLIGHT)))
        report.append(dict(stage=stage, arm=arm, rows=len(rows), answers=len(rows) * SAMPLES, tokens_m=round(tok / 1e6, 2),
                           minutes=round(minutes), cu=round(minutes / 60 * L4_CU_H, 1)))
    gen_min = total / L4_TOK_S / 60
    max_minutes = int(SETUP_MIN + 12 + gen_min * 1.5 + 30)
    p = dict(session=f'bed4-{name}', gpu='L4', max_minutes=max_minutes, max_cu=round(max_minutes / 60 * L4_CU_H + 1, 1), poll_s=120,
             local=str(Path(local) / f'session-{name}'), uploads=uploads, stages=stages)
    return p, dict(session=name, stages=report, tokens_m=round(total / 1e6, 2), gen_minutes=round(gen_min),
                   expected_cu=round((gen_min + SETUP_MIN + 12) / 60 * L4_CU_H, 1), max_minutes=max_minutes, max_cu=p['max_cu'])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--bundle', required=True)
    ap.add_argument('--rows', required=True, help='the folder bed4_fp_rows.py wrote')
    ap.add_argument('--local', required=True, help='where the merged rows and each session\'s pulls go (outside the repository)')
    ap.add_argument('--out', help='where plan-<s>.json go (default --local)')
    a = ap.parse_args()
    out = Path(a.out or a.local)
    out.mkdir(parents=True, exist_ok=True)
    for name in SESSIONS:
        p, rep = plan(name, a.rows, a.bundle, Path(a.local) / name)
        (out / f'plan-{name}.json').write_text(json.dumps(p, indent=1), encoding='utf-8')
        print(json.dumps(rep))


if __name__ == '__main__':
    main()
