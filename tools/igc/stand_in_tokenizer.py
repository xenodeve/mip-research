"""stand_in_tokenizer.py: a stand-in for `transformers.AutoTokenizer` on a machine without transformers (the PC preflight, 2026-11-25).

It reads a Hugging Face `tokenizer.json` (byte-level BPE: Qwen3.5's vocabulary of 248,044 pieces plus its added tokens) and gives
tir4b what it calls: len(), decode(ids), encode(text), convert_tokens_to_ids(text), apply_chat_template(...), eos_token_id,
unk_token_id, name_or_path. scripts/pc/stand_in_hf/transformers/ makes it importable as `transformers` for a tir4b subprocess.

Limits (read before trusting a result made with it):
- decode is exact: the GPT-2 byte map over each piece, special tokens as their own text (checked: the stored answers of
  results/token-channel decode to their records' text);
- encode is NOT the model's tokenization: a greedy longest match over the vocabulary, special tokens first, without the
  pre-tokenizer regex or the merges. It returns ids that decode back to the text, which is all a replay needs; token counts and
  token boundaries of encoded text (prompts, software's inserted text) differ from the real tokenizer's;
- apply_chat_template writes Qwen's ChatML by hand (`<|im_start|>role\\n...<|im_end|>\\n`, then `<think>\\n`), not the checkpoint's
  jinja template; tools (PYTHON_TOOL) are ignored;
- GenerationConfig.from_pretrained raises OSError (no generation_config.json), as for Qwen3.5-4B; tir4b then reads config.json.

Memory: the vocabulary is held twice (piece -> id, id -> piece) plus a decode cache of one string per id, about 100 MB for Qwen;
tokenizer.json's merges are dropped after loading. decode of a long id list builds one bytes object, never a list per piece.
"""
import json
from pathlib import Path


def _bytes_to_unicode():
    bs = list(range(ord('!'), ord('~') + 1)) + list(range(ord('\xa1'), ord('\xac') + 1)) + list(range(ord('\xae'), ord('\xff') + 1))
    cs = bs[:]
    n = 0
    for b in range(256):
        if b not in bs:
            bs.append(b)
            cs.append(256 + n)
            n += 1
    return dict(zip(bs, map(chr, cs)))


B2U = _bytes_to_unicode()
U2B = {v: k for k, v in B2U.items()}


class StandInTokenizer:
    def __init__(self, path):
        path = Path(path)
        t = json.loads((path / 'tokenizer.json').read_text(encoding='utf-8'))
        self.name_or_path = str(path)
        vocab = t['model']['vocab']
        self.special = {a['content']: a['id'] for a in t.get('added_tokens', ())}
        del t   # the merges: not used
        self.vocab = dict(vocab)
        self.vocab.update(self.special)
        self.inv = {i: s for s, i in self.vocab.items()}
        self.n = max(self.inv) + 1
        self.maxlen = max(len(s) for s in self.vocab)
        self._specials = sorted(self.special, key=len, reverse=True)
        self._bytes = {}   # id -> bytes of the piece
        self._text = {}    # id -> decoded text of the piece alone
        self.eos_token_id = self.special.get('<|im_end|>')
        self.unk_token_id = None
        # the added tokens by name, as a transformers tokenizer exposes them: tir4b.think_close_id reads the chat template's
        # thinking close from them (the third review, H10); without them the stand-in's template gave no close
        self.added_tokens_encoder = dict(self.special)
        self.all_special_tokens = list(self.special)

    def __len__(self):
        return self.n

    def convert_tokens_to_ids(self, s):
        return self.vocab.get(s, self.unk_token_id)

    def _piece(self, i):
        b = self._bytes.get(i)
        if b is None:
            s = self.inv.get(i)
            b = b'' if s is None else s.encode('utf-8') if s in self.special else bytes(U2B.get(c, 63) for c in s)
            self._bytes[i] = b
        return b

    def decode(self, ids, skip_special_tokens=False):
        if len(ids) == 1:
            i = ids[0]
            t = self._text.get(i)
            if t is None:
                t = self._text[i] = self._piece(i).decode('utf-8', 'replace')
            return t
        buf = bytearray()
        for i in ids:
            buf += self._piece(i)
        return buf.decode('utf-8', 'replace')

    def encode(self, text, add_special_tokens=False):
        out, i = [], 0
        while i < len(text):
            sp = next((s for s in self._specials if text.startswith(s, i)), None)
            if sp is not None:
                out.append(self.special[sp])
                i += len(sp)
                continue
            j = text.find('<', i + 1)
            j = len(text) if j < 0 else j
            u = ''.join(B2U[b] for b in text[i:j].encode('utf-8'))
            k = 0
            while k < len(u):
                for size in range(min(self.maxlen, len(u) - k), 0, -1):
                    piece = u[k:k + size]
                    tid = self.vocab.get(piece)
                    if tid is not None and piece not in self.special:
                        out.append(tid)
                        k += size
                        break
                else:
                    raise ValueError(f'no token for {u[k]!r}')
            i = j
        return out

    def apply_chat_template(self, messages, tokenize=False, add_generation_prompt=True, enable_thinking=True, tools=None, **kw):
        s = ''.join(f"<|im_start|>{m['role']}\n{m['content']}<|im_end|>\n" for m in messages)
        if add_generation_prompt:
            s += '<|im_start|>assistant\n' + ('<think>\n' if enable_thinking else '<think>\n\n</think>\n\n')
        return self.encode(s) if tokenize else s


class AutoTokenizer:
    @staticmethod
    def from_pretrained(path, **kw):
        return StandInTokenizer(path)


class GenerationConfig:
    @staticmethod
    def from_pretrained(path, **kw):
        raise OSError('the stand-in has no generation_config.json')
