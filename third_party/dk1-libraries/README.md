# DK1's libraries (linked, not copied)

DK1 (`tools/dk1/`, plan `docs/plans/2026-12-02-modules-master-plan.md`, section DK) uses three libraries installed with pip
(2026-12-02, ruling 6: existing libraries over our own code). None of their code is copied into this repository; each is
imported at run time, and the tests that need one skip with the reason when it is absent.

| Package | Version installed | Licence | Used for |
|---|---|---|---|
| `tantivy` (tantivy-py, bindings to the Tantivy search engine) | 0.27.0 | MIT (`pip show`: `License-Expression: MIT`; the engine is MIT) | the on-disk inverted index, sentence-level BM25 (K1 1.2, B 0.75, the library's constants), the analyzer |
| `pyarrow` | 26.0.1 | Apache-2.0 (`pip show`: `License-Expression: Apache-2.0`) | streaming read of the dump's parquet (`iter_batches`), the atom and key tables |
| `blingfire` (Microsoft Bling Fire) | 0.1.8 | MIT (the wheel's `LICENSE` file: "MIT License, Copyright (c) Microsoft Corporation"; `pip show` reports UNKNOWN) | the sentence split with character offsets |

Install: `pip install tantivy pyarrow blingfire` (all three ship Windows wheels for CPython 3.11; no compiler, no Java).
