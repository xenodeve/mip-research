"""fork_resume.py: finish a fork arm that stopped part way (tools/igc/fork_probe.py has no --resume).

  python scripts/pc/fork_resume.py --done DIR --out DIR2 --model M --server URL --forks F --arm A --kind K --samples S --seed 1 --live L

Builds the same pre-seeded Rollouts fork_probe builds (fork_probe.build_rollout, seed tir4b.seed_of(seed, row id, sample): a seed
fixed by the key, not by the order of the run), drops the (id, sample) keys DIR already holds, drives the rest, and writes DIR2 with
the records of both (DIR's as they were, the new ones), so the arm is whole and still pairs with the other arm key by key.

Why it exists (2026-11-30, bed 4 st-factor-fact fork test, arm base): llama-server answered 500 `does not match the expected
Content-only format` (a reply that ended inside a UTF-8 character) on one request; tir4b.post_waiting then sent it again 3 times
with the same body (moved since 5894376: each resend now moves the seed too), and the request's seed is (seed + reseed + len(out)), so the same reply came back each time and the whole arm stopped
at 14 of 64. Here a refused request is sent again at once with the seed moved by one per refusal (the server samples it anew), up to
8 times; every move is printed and written to DIR2/reseeded.json with the request's seed and token count, so the answers it touched
are known. Any other error goes on to post_waiting unchanged (the KV pool wait).
"""
import argparse
import io
import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from tools.igc import fork_probe, tir4b  # noqa: E402

REFUSED = 'expected Content-only format'


def make_post(server_url, moved):
    url = server_url.rstrip('/') + '/completion'

    def once(body):
        req = urllib.request.Request(url, data=json.dumps(body).encode('utf-8'), headers={'Content-Type': 'application/json'})
        with urllib.request.urlopen(req, timeout=3600) as reply:
            return json.loads(reply.read().decode('utf-8'))

    def send(body):
        for n in range(9):
            b = body if n == 0 else dict(body, seed=(body['seed'] + n) % 2**31)
            try:
                return once(b)
            except urllib.error.HTTPError as e:
                said = e.read() if e.code == 500 else b''
                if e.code == 500 and REFUSED in said.decode('utf-8', 'replace') and n < 8:
                    moved.append(dict(seed=body['seed'], moved_to=(body['seed'] + n + 1) % 2**31,
                                      prompt_tokens=len(body.get('prompt') or [])))
                    print(f'refused format; sent again with seed +{n + 1}', flush=True)
                    continue
                raise urllib.error.HTTPError(e.url, e.code, e.msg, e.hdrs, io.BytesIO(said))
        raise RuntimeError('unreachable')

    return lambda body: tir4b.post_waiting(send, body)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--done', required=True)
    p.add_argument('--out', required=True)
    p.add_argument('--model', required=True)
    p.add_argument('--server', required=True)
    p.add_argument('--forks', required=True)
    p.add_argument('--arm', required=True)
    p.add_argument('--kind', required=True)
    p.add_argument('--samples', type=int, default=2)
    p.add_argument('--seed', type=int, default=1)
    p.add_argument('--live', type=int, default=4)
    a = p.parse_args(argv)

    from transformers import AutoTokenizer, GenerationConfig
    done_dir, out = Path(a.done), Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    old_arm = json.loads((done_dir / 'arm.json').read_text(encoding='utf-8'))
    for k in ('forks', 'arm', 'kind', 'samples', 'seed'):
        if str(old_arm[k]) != str(getattr(a, k)):
            raise SystemExit(f'{k}: {getattr(a, k)} differs from the stopped run ({old_arm[k]})')
    old_rec = json.loads((done_dir / 'records.json').read_text(encoding='utf-8'))
    old_ids = [ln for ln in (done_dir / 'ids.jsonl').read_text(encoding='utf-8').splitlines() if ln.strip()]
    have = {(r['id'], r['sample']) for r in old_rec}

    rows = [json.loads(ln) for ln in Path(a.forks).read_text(encoding='utf-8').splitlines() if ln.strip()]
    rows = [r for r in rows if r.get('fork_kind') == a.kind]
    tok = AutoTokenizer.from_pretrained(a.model)
    ids = tir4b.Ids(tok, tir4b.eos_ids(a.model, tok, GenerationConfig))
    rollouts = [fork_probe.build_rollout(r, k, tir4b.seed_of(a.seed, r['id'], k), a.arm, a.kind, ids, tok)
                for r in rows for k in range(a.samples) if (r['id'], k) not in have]
    print(f'{len(have)} answers kept from {done_dir}, {len(rollouts)} to run', flush=True)
    (out / 'arm.json').write_text(json.dumps(dict(old_arm, resumed_from=str(done_dir), kept=len(have)), default=str), encoding='utf-8')

    moved, began, written = [], time.monotonic(), [0, 0.0]

    def save(last=False):
        new = [r for r in rollouts if r.finish]
        if len(new) == written[0] and not last or (not last and time.monotonic() - written[1] < 30):
            return
        written[0], written[1] = len(new), time.monotonic()
        recs = old_rec + [fork_probe.fork_record(r) for r in new]
        (out / 'records.json').write_text(json.dumps(recs, ensure_ascii=False), encoding='utf-8')
        with open(out / 'ids.jsonl', 'w', encoding='utf-8') as f:
            for ln in old_ids:
                f.write(ln + '\n')
            for r in new:
                f.write(json.dumps(dict(id=r.row['id'], sample=r.sample, prompt_ids=r.prompt, out_ids=r.out, spans=r.spans)) + '\n')
        (out / 'reseeded.json').write_text(json.dumps(moved), encoding='utf-8')
        print(f'{len(recs)}/{len(have) + len(rollouts)} done, {sum(x["right"] for x in recs)} right, '
              f'{round(time.monotonic() - began)} s', flush=True)

    tir4b.drive_http(make_post(a.server, moved), tok, ids, rollouts, lambda: None, live_most=a.live, on_round=save)
    save(last=True)
    recs = json.loads((out / 'records.json').read_text(encoding='utf-8'))
    (out / 'report.json').write_text(json.dumps(dict(
        kind=a.kind, arm=a.arm, answers=len(recs), right=sum(r['right'] for r in recs), kept=len(have), reseeded=len(moved),
        tokens=sum(r['tokens'] for r in recs), continuation_tokens=sum(r['continuation_tokens'] for r in recs),
        finish={f: sum(r['finish'] == f for r in recs) for f in sorted({r['finish'] for r in recs})})), encoding='utf-8')


if __name__ == '__main__':
    main()
