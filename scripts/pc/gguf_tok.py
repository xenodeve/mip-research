"""gguf_tok.py: a decode-only stand-in for the Qwen3.5 tokenizer, read from a GGUF file's header, for replays on a machine without
transformers (2026-11-25). The vocabulary is the header's tokenizer.ggml.tokens (byte-level BPE, GPT-2 byte map); special tokens are
their own text. Checked: the stored answers of results/token-channel (dev1, dev2, miss1; arms a and b; 144 answers) decode from their
ids.jsonl to their records' text exactly, 144 of 144, with the Qwen3.6-35B-A3B GGUF (tokenizer.ggml.pre `qwen35`, 248,320 tokens).

GgufTok(path): decode(ids), len(), convert_tokens_to_ids(text), encode(text) for a text that is one token (what tir4b.Ids needs).
"""
import struct


def _read_tokens(path):
    sizes = {0: 'B', 1: 'b', 2: 'H', 3: 'h', 4: 'I', 5: 'i', 6: 'f', 7: '?', 10: 'Q', 11: 'q', 12: 'd'}

    def rd(f, fmt):
        return struct.unpack('<' + fmt, f.read(struct.calcsize('<' + fmt)))[0]

    def rstr(f):
        return f.read(rd(f, 'Q')).decode('utf-8', 'replace')

    def rval(f, t):
        if t in sizes:
            return rd(f, sizes[t])
        if t == 8:
            return rstr(f)
        if t == 9:
            et, n = rd(f, 'I'), rd(f, 'Q')
            return [rval(f, et) for _ in range(n)]
        raise ValueError(f'GGUF value type {t}')

    meta = {}
    with open(path, 'rb') as f:
        if f.read(4) != b'GGUF':
            raise ValueError('not a GGUF file')
        rd(f, 'I')
        rd(f, 'Q')
        for _ in range(rd(f, 'Q')):
            k, t = rstr(f), None
            t = rd(f, 'I')
            meta[k] = rval(f, t)
            if 'tokenizer.ggml.tokens' in meta and 'tokenizer.ggml.token_type' in meta:
                break
    return meta['tokenizer.ggml.tokens'], meta['tokenizer.ggml.token_type'], meta.get('tokenizer.ggml.pre')


def _byte_decoder():
    bs = list(range(ord('!'), ord('~') + 1)) + list(range(ord('¡'), ord('¬') + 1)) + list(range(ord('®'), ord('ÿ') + 1))
    cs, n = bs[:], 0
    for b in range(256):
        if b not in bs:
            bs.append(b)
            cs.append(256 + n)
            n += 1
    return {chr(c): b for b, c in zip(bs, cs)}


class GgufTok:
    def __init__(self, path):
        self.tokens, types, self.pre = _read_tokens(path)
        bd = _byte_decoder()
        self.raw = []
        for t, ty in zip(self.tokens, types):
            try:
                self.raw.append(bytes(bd[c] for c in t) if ty == 1 else t.encode('utf-8'))
            except KeyError:
                self.raw.append(t.encode('utf-8'))
        self.by_text, self.by_raw = {}, {}
        for i, t in enumerate(self.tokens):
            self.by_text.setdefault(t, i)
        for i, r in enumerate(self.raw):
            self.by_raw.setdefault(r, i)
        self.name_or_path, self.unk_token_id = f'gguf:{path}', None

    def __len__(self):
        return len(self.tokens)

    def decode(self, ids, **kw):
        return b''.join(self.raw[i] for i in ids).decode('utf-8', 'replace')

    def convert_tokens_to_ids(self, t):
        return self.by_text.get(t, self.unk_token_id)

    def encode(self, text, add_special_tokens=False):
        i = self.by_raw.get(text.encode('utf-8'))
        if i is None:
            raise ValueError('GgufTok encodes only a text that is one token: ' + repr(text))
        return [i]


def load(model='D:/models/Qwen3.5-4B', gguf='D:/models/qwen36/Qwen3.6-35B-A3B-NVFP4.gguf'):
    """The 4B's tokenizer from transformers when it is installed and the model is there, else the GGUF stand-in."""
    try:
        from transformers import AutoTokenizer
        return AutoTokenizer.from_pretrained(model), 'transformers ' + model
    except Exception:   # noqa: BLE001 - no transformers or no model: the stand-in
        return GgufTok(gguf), 'GGUF vocabulary ' + gguf
