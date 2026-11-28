"""bpe_encode.py: a full byte-level BPE encoder over tokenizer.json (no transformers here), on top of tools.igc.vocab_json.VocabTokenizer.
For CPU replays of records that hold text but no token ids (results/arithmetic-mode); scripts/pc/loop_census.py uses it."""
import json
import unicodedata
from functools import lru_cache

import regex

from tools.igc.vocab_json import VocabTokenizer, _byte_decoder


class BpeTokenizer(VocabTokenizer):
    def __init__(self, path):
        super().__init__(path)
        d = json.load(open(path, encoding='utf-8'))
        self.vocab = d['model']['vocab']
        merges = d['model']['merges']
        self.ranks = {tuple(m.split(' ', 1)) if isinstance(m, str) else tuple(m): i for i, m in enumerate(merges)}
        self.pat = regex.compile(d['pre_tokenizer']['pretokenizers'][0]['pattern']['Regex'])
        self.enc_byte = {b: c for c, b in _byte_decoder().items()}
        specials = sorted(self.special, key=len, reverse=True)
        self.split_special = regex.compile('(' + '|'.join(regex.escape(s) for s in specials) + ')')
        self._bpe = lru_cache(maxsize=200000)(self._bpe_raw)

    def _bpe_raw(self, word):
        parts = list(word)
        while len(parts) > 1:
            best = None
            for i in range(len(parts) - 1):
                r = self.ranks.get((parts[i], parts[i + 1]))
                if r is not None and (best is None or r < best[0]):
                    best = (r, i)
            if best is None:
                break
            i = best[1]
            parts[i:i + 2] = [parts[i] + parts[i + 1]]
        return tuple(self.vocab[p] for p in parts)

    def encode(self, text, add_special_tokens=False):
        out = []
        for chunk in self.split_special.split(text):
            if not chunk:
                continue
            if chunk in self.special:
                out.append(self.special[chunk])
                continue
            chunk = unicodedata.normalize('NFC', chunk)
            for w in self.pat.findall(chunk):
                out.extend(self._bpe(''.join(self.enc_byte[b] for b in w.encode('utf-8'))))
        return out

    def __call__(self, text, **kw):
        return {'input_ids': self.encode(text)}
