# llguidance (linked, not copied)

MIP-Syntax (SY4 `--syntax-count`, SY5 `--syntax-soft`; `tools/igc/syntax_guard.py`) reads tool calls and ```` ```json ```` blocks with
llguidance's matcher on the model's token ids (the engine chosen on 2026-12-02 from the SY3 reading,
`docs/plans/2026-12-02-sy3-grammar-engines.md`; ruling 6, existing libraries over our own code). None of its code is copied into this
repository; it is imported at run time, and the tests that need it skip with the reason when it is absent (the readers then fall back
to the stdlib ones, `JsonPrefix` and `call_prefix`, and the record says which engine read the answer).

| Package | Version installed | Licence | Used for |
|---|---|---|---|
| `llguidance` (guidance-ai/llguidance, Rust core with Python bindings) | 1.9.1 (wheel `cp39-abi3-win_amd64`, no Python dependencies) | MIT (the wheel's `LICENSE`: "MIT License, Copyright (c) Microsoft Corporation"; `pip show`: `License-Expression: MIT`) | `LLTokenizer` from the 4B's `tokenizer.json` with `n_vocab` 248,320 (the logit row; checked: `vocab_size` 248,320 and every gate text read); `LLMatcher` with a Lark grammar written from the template's call marks and the row's schemas (`%json` for typed values), or JSON for a fenced block; `consume_token` (the mark), `validate_tokens` (a candidate, state unchanged), `compute_bitmask` (measured only) |

Install: `pip install llguidance` (Windows wheel for CPython 3.9+; no compiler).

Not used: llguidance inside llama.cpp (`-DLLAMA_LLGUIDANCE=ON`); the grammar runs in MIP's Python service, not in the engine.
