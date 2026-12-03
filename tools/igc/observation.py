"""The token prefix of a recorded first-window prompt (`mixed.<i>.meta.json` + `mixed.<i>.tokens.bin`), bounded and checked.

Tokens only: the state and logit files beside them belonged to the hidden-state group, cut 2026-11-25 (docs/learned.md), and are
never read here. The external bench takes its prompt wrapper from these prefixes (output_examples.wrapped_prefix).
"""
import hashlib
import json
from pathlib import Path
import stat
import struct


def load_prefix(root, index):
    """Bounded original input tokens only; no tensor/array runtime allocation."""
    _, _, meta, meta_raw, tokens_raw, tokens = _prefix_parts(root, index)
    return {**meta, 'prefix_tokens':list(tokens),
            'prefix_sha256':hashlib.sha256(tokens_raw).hexdigest(),
            'metadata_sha256':hashlib.sha256(meta_raw).hexdigest()}


def _read(path, size=None, limit=1 << 20):
    try:
        info = path.lstat()
        if not stat.S_ISREG(info.st_mode) or getattr(info, 'st_file_attributes', 0) & 0x400:
            raise ValueError('observation must be a regular non-reparse file')
        if info.st_size > limit or (size is not None and info.st_size != size):
            raise ValueError('observation byte count')
        data = path.read_bytes()
        if len(data) != info.st_size:
            raise ValueError('observation changed while reading')
        return data
    except OSError as error:
        raise ValueError('observation file unavailable') from error


def _prefix_parts(root, index):
    if type(index) is not int or not 0 <= index < 1024:
        raise ValueError('observation index')
    root = Path(root)
    prefix = f'mixed.{index}'
    meta_raw = _read(root / (prefix + '.meta.json'), limit=4096)
    meta = json.loads(meta_raw)
    if not isinstance(meta, dict):
        raise ValueError('observation metadata object')
    required = {'version':1, 'row':0, 'n_embd':2560, 'hc':4, 'n_vocab':248320}
    if any(type(meta.get(k)) is not int or meta[k] != value for k, value in required.items()):
        raise ValueError('observation format or geometry')
    if meta.get('kind') != 'first_window_observation' or meta.get('stage') != 'head_mixed_after_final_hc':
        raise ValueError('observation stage')
    for key in ('position', 'token', 'prompt_tokens'):
        if type(meta.get(key)) is not int:
            raise ValueError('observation boundary type')
    count = meta['prompt_tokens']
    if not 1 <= count <= 262144 or meta['position'] != count-1 or not 0 <= meta['token'] < 248320:
        raise ValueError('observation boundary')
    tokens_raw = _read(root / (prefix + '.tokens.bin'), count*4)
    tokens = struct.unpack('<'+'i'*count, tokens_raw)
    if any(token < 0 or token >= 248320 for token in tokens) or tokens[-1] != meta['token']:
        raise ValueError('observation token prefix')
    return root,prefix,meta,meta_raw,tokens_raw,tokens
