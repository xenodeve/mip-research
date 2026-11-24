"""vocab_json.py: a decode-only tokenizer read straight from a byte-level BPE tokenizer.json (Qwen3.5's), for CPU replays on a
machine without transformers. decode, convert_tokens_to_ids, len and encode of a string that is one token (`\\n`, `\\n\\n`): what
tir4b.Ids and the replays need; it does not split text into tokens.

VocabTokenizer(path)
"""
import json


def _byte_decoder():
    bs = list(range(ord('!'), ord('~') + 1)) + list(range(ord('¡'), ord('¬') + 1)) + list(range(ord('®'), ord('ÿ') + 1))
    cs = bs[:]
    n = 0
    for b in range(256):
        if b not in bs:
            bs.append(b)
            cs.append(256 + n)
            n += 1
    return {chr(c): b for b, c in zip(bs, cs)}


class VocabTokenizer:
    def __init__(self, path):
        with open(path, encoding='utf-8') as f:
            d = json.load(f)
        bd = _byte_decoder()
        self.bytes = {i: bytes(bd[c] for c in piece) for piece, i in d['model']['vocab'].items()}
        self.special = {}
        for a in d.get('added_tokens', ()):
            self.bytes[a['id']] = a['content'].encode('utf-8')
            self.special[a['content']] = a['id']
        self.n = max(self.bytes) + 1
        self.rev = {v: k for k, v in self.bytes.items()}
        self.eos_token_id = self.special.get('<|endoftext|>')

    def decode(self, ids, **_):
        return b''.join(self.bytes.get(i, b'') for i in ids).decode('utf-8', 'replace')

    def convert_tokens_to_ids(self, s):
        return self.special[s] if s in self.special else self.rev[s.encode('utf-8')]

    def encode(self, text, add_special_tokens=False):
        b = text.encode('utf-8')
        if b in self.rev:
            return [self.rev[b]]
        raise NotImplementedError(f'vocab_json encodes only a string that is one token, not {text!r}')

    def __len__(self):
        return self.n
