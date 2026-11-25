"""channel_signals.py: the engine's signals on the token channel, received and stored by the MIP service; record only (2026-11-25).

The developer, 2026-11-25: "Do the seven detection points as proposed. The MoE router will be used too, on one condition: only for MoE
LLMs." The points of an inference engine MIP reads: (1) the tokenizer and chat template, (2) the logits before the sampler, (3) the
sampler chain, (4) the slot and KV state, (5) the finish reason, (6) the drafter, (7) the MoE router (MoE models only). Points 1 and 5
MIP had; this module receives 2, 3, 6 and 7 (design: docs/plans/2026-11-12-mip-token-channel-design.md, "The engine's signals"; the
shim's side: third_party/llama.cpp/README.md). Nothing here acts: a signal is stored, counted, and handed to stream detectors that
declare they need it (stream_detect.Detector.needs).

Wire (every key optional; a shim that sends none is served as before):
- `open` + `sig: [..]` (the signals this shim sends: `tokprob`, `cand`, `draft`, `router`), `tpk` (tokprob's k), `seed` (the chain's
  seed, with `cand`), `moe: {layers, n_expert, k}` (with `router`, sent only by a shim whose model is a mixture of experts, read from
  the model's metadata), `synthetic: true` (the fake server: every value is made up).
- `tok` + `p`, `h`, `top: [[id, p], ..]`, `w: [[id, p], ..]` (tokprob: the token's probability and the entropy under the raw softmax at
  the head of the chain, the top k, the watched ids) and `r` (router: base64 of layers x k uint8 expert ids, layer-major, in the
  router's order) with `rs` (base64 of layers x k float16 gate weights, optional).
- `cand` {slot, seq, n, drawn: [id, p], allowed: [[id, p | null], ..]}: at a plan's step or an awaited dist, what the whole sampler
  chain left (n candidates with p > 0, p after truncation and temperature); before that step's `tok`.
- `draft` {slot, at, ids, acc}: a speculative step's draft tokens (from position `at` of the request) and how many the target accepted.
- service -> shim `watch` {ids}: the ids whose raw probability goes with every `tok`; sent only to a shim whose `caps` name `watch`.

SignalDesk(): .open(key, slot_msg) .tok(key, pos, msg) -> dict | None .cand(key, msg, event) .draft(key, msg) .counts .record(key, out)
"""
import base64
import struct
import zlib
from collections import Counter

SIGNALS = ('tokprob', 'cand', 'draft', 'router')
WATCH_MOST = 256   # the shim keeps at most this many watched ids


def router_ids(m, moe):
    """The router's picks of one `tok`: a list of `layers` lists of k expert ids, or None."""
    if not m.get('r') or not moe:
        return None
    raw = base64.b64decode(m['r'])
    k = int(moe.get('k') or 0)
    if k <= 0 or len(raw) % k:
        return None
    return [list(raw[i:i + k]) for i in range(0, len(raw), k)]


def router_weights(m, moe):
    if not m.get('rs') or not moe:
        return None
    raw = base64.b64decode(m['rs'])
    k = int(moe.get('k') or 0)
    vals = struct.unpack(f'<{len(raw) // 2}e', raw[:len(raw) // 2 * 2])
    return [list(vals[i:i + k]) for i in range(0, len(vals), k)] if k > 0 else None


def token_signal(m, moe=None):
    """The per-token field a stream detector reads (stream_detect.Stream.sig): {'tokprob': {p, h, top, w}, 'router': {...}} for
    the signals this `tok` carries; None when it carries none."""
    out = {}
    if 'p' in m:
        out['tokprob'] = dict(p=m.get('p'), h=m.get('h'), top=[tuple(x) for x in m.get('top') or ()],
                              w={int(t): p for t, p in m.get('w') or ()})
    ids = router_ids(m, moe)
    if ids is not None:
        out['router'] = dict(ids=ids, weights=router_weights(m, moe))
    return out or None


class _Log:
    """One answer's signals: per token packed bytes (tokprob), router picks, cand and draft messages; positions in the answer."""

    def __init__(self):
        self.tok = {}      # pos -> (id, packed tokprob bytes)
        self.router = {}   # pos -> (id, bytes)
        self.cand, self.draft = [], []
        self.sig, self.tpk, self.seed, self.moe, self.synthetic = set(), 0, None, None, False


def pack_tokprob(m):
    """id, p, h (float16) then the top k and the watched ids as (id int32, p float16): 9 + 6 (k + w) bytes."""
    top, w = m.get('top') or (), m.get('w') or ()
    out = [struct.pack('<iee', int(m['id']), _f16(m.get('p')), _f16(m.get('h'))), struct.pack('<B', min(len(top), 255))]
    out += [struct.pack('<ie', int(t), _f16(p)) for t, p in list(top)[:255]]
    out.append(struct.pack('<B', min(len(w), 255)))
    out += [struct.pack('<ie', int(t), _f16(p)) for t, p in list(w)[:255]]
    return b''.join(out)


def unpack_tokprob(b):
    tid, p, h = struct.unpack_from('<iee', b, 0)
    at = 8
    n = b[at]
    at += 1
    top = [struct.unpack_from('<ie', b, at + 6 * i) for i in range(n)]
    at += 6 * n
    n = b[at]
    at += 1
    w = [struct.unpack_from('<ie', b, at + 6 * i) for i in range(n)]
    return dict(id=tid, p=p, h=h, top=top, w=w)


def _f16(x):
    try:
        x = float(x)
    except (TypeError, ValueError):
        return float('nan')
    return max(-65504.0, min(65504.0, x))


class SignalDesk:
    """The service's store of every answer's signals, keyed by the answer (id(rollout)), and the counts per signal kind."""

    def __init__(self):
        self.logs = {}
        self.counts = Counter()
        self.watch = set()

    def log(self, key):
        return self.logs.setdefault(key, _Log())

    def open(self, key, slot):
        """A request opened: what its shim declared (slot: the service's dict of the open message)."""
        lg = self.log(key)
        sig = slot.get('sig') or set()
        lg.sig |= sig
        lg.tpk = slot.get('tpk') or lg.tpk
        lg.seed = slot.get('seed', lg.seed)
        lg.moe = slot.get('moe') or lg.moe
        lg.synthetic = lg.synthetic or bool(slot.get('synthetic'))
        for s in sig:
            self.counts[f'opens with {s}'] += 1
        if 'router' in sig and not slot.get('moe'):
            self.counts['router declared without moe (ignored)'] += 1

    def tok(self, key, pos, m):
        """A `tok` with signals at position `pos` of the answer: stored, counted; returns the detectors' per-token field."""
        lg = self.log(key)
        moe = lg.moe if 'router' in lg.sig else None
        if 'p' in m:
            lg.tok[pos] = (int(m['id']), pack_tokprob(m))
            self.counts['tokprob'] += 1
            if m.get('w'):
                self.counts['tokprob watched'] += 1
        if m.get('r'):
            if moe:
                lg.router[pos] = (int(m['id']), base64.b64decode(m['r']) + (base64.b64decode(m['rs']) if m.get('rs') else b''))
                self.counts['router'] += 1
            else:
                self.counts['router refused (no moe in open)'] += 1
        return token_signal(m, moe)

    def cand(self, key, pos, m, event=None):
        lg = self.log(key)
        lg.cand.append(dict(at=pos, seq=m.get('seq'), n=m.get('n'), drawn=m.get('drawn'), allowed=m.get('allowed')))
        self.counts['cand'] += 1
        if event is not None and m.get('allowed'):
            if 'cand_n' not in event:   # the value's first step, as dist_rank: a resume keeps the first
                kept = [t for t, p in m['allowed'] if p is not None]
                event['cand_n'] = m.get('n')
                event['cand_allowed_kept'] = len(kept)
                event['cand_allowed'] = len(m['allowed'])
                event['cand_drawn_p'] = (m.get('drawn') or [None, None])[1]

    def draft(self, key, base, m):
        lg = self.log(key)
        lg.draft.append(dict(at=base + int(m.get('at') or 0), ids=list(m.get('ids') or ()), acc=int(m.get('acc') or 0)))
        self.counts['draft'] += 1
        self.counts['draft tokens'] += len(m.get('ids') or ())
        self.counts['draft accepted'] += int(m.get('acc') or 0)

    def record(self, key, out):
        """The answer's signals for signals.jsonl, kept only where the stored token is the answer's own token at that position (a
        cut or a resume re-used a position: the last one written there stands). None when no signal came."""
        lg = self.logs.get(key)
        if lg is None or not (lg.tok or lg.router or lg.cand or lg.draft):
            return None
        rec = dict(sig=sorted(lg.sig), synthetic=lg.synthetic)
        if lg.tok:
            keep = [(pos, b) for pos, (tid, b) in sorted(lg.tok.items()) if pos < len(out) and out[pos] == tid]
            blob = b''.join(struct.pack('<iH', pos, len(b)) + b for pos, b in keep)
            rec['tokprob'] = dict(k=lg.tpk, n=len(keep), z=base64.b64encode(zlib.compress(blob, 6)).decode('ascii'),
                                  bytes=len(blob))
        if lg.router:
            keep = [(pos, b) for pos, (tid, b) in sorted(lg.router.items()) if pos < len(out) and out[pos] == tid]
            blob = b''.join(struct.pack('<iH', pos, len(b)) + b for pos, b in keep)
            rec['router'] = dict(moe=lg.moe, n=len(keep), z=base64.b64encode(zlib.compress(blob, 6)).decode('ascii'), bytes=len(blob))
        if lg.cand:
            rec['cand'] = lg.cand
        if lg.draft:
            rec['draft'] = lg.draft
        if lg.seed is not None:
            rec['seed'] = lg.seed
        return rec


def read_tokprob(rec):
    """signals.jsonl's tokprob of one answer -> {pos: dict(id, p, h, top, w)}."""
    if not rec or 'tokprob' not in rec:
        return {}
    blob = zlib.decompress(base64.b64decode(rec['tokprob']['z']))
    out, at = {}, 0
    while at < len(blob):
        pos, n = struct.unpack_from('<iH', blob, at)
        at += 6
        out[pos] = unpack_tokprob(blob[at:at + n])
        at += n
    return out
