"""The chat wrapper of a reference run's prompts, read from its recorded token prefixes (the external bench's prompt form)."""
import json
from tools.igc.observation import _read,load_prefix


def wrapped_prefix(reference,tokenizer):
    """The bytes before and after the question in every recorded prompt of `reference`: the same for every row, and the tokenizer
    must encode the whole back to the recorded ids. Reads the token prefixes only (observation.load_prefix), never a model state."""
    original=json.loads(_read(reference/'corpus.json',limit=1024**2))['rows']
    prefix=suffix=None
    for i,row in enumerate(original):
        observed=load_prefix(reference,i);tokens=observed['prefix_tokens']
        raw=tokenizer.decode_bytes(tokens);prompt=row['prompt'].encode('utf-8')
        if raw.count(prompt)!=1:raise ValueError('output wrapper occurrence')
        at=raw.index(prompt)
        if prefix is None:prefix,suffix=raw[:at],raw[at+len(prompt):]
        if raw!=prefix+prompt+suffix or tokenizer.encode(raw.decode('utf-8'))!=tokens:
            raise ValueError('output native wrapper fidelity')
    return prefix,suffix
