# SY3: the grammar engines that exist, compared for MIP-Syntax (reading, 2026-12-02)

**ภาษาไทย:** ฉบับภาษาไทยเต็มอยู่ท้ายหน้า ([ภาษาไทย](#sy3-grammar-engine-ที่มีอยู่-เทียบสำหรับ-mip-syntax-อ่านเอกสาร-2026-12-02)).

**Status.** A reading, no code, no run, nothing installed. It answers item SY3 of
[`2026-12-02-modules-master-plan.md`](2026-12-02-modules-master-plan.md): "The grammar engine chosen from what exists (XGrammar,
llguidance, SynCode; each permissive by GitHub's metadata) ... compare on: a viable-prefix check per token inside the channel's 50 ms
wait, the 248,320-row logit width, a mask kept in the service or in the shim." The choice is the advisor's; section 4 is a
recommendation for the advisor, not a decision. Nothing here changes a rule of MIP and nothing here is a result: no engine was run on
the 4B's tokenizer, so every speed below is a number the projects publish, on another tokenizer and another machine.

**Who verified what.** The licences, the wheel lists, the dependency lists and the repository dates are GitHub's and PyPI's own
metadata (`gh api repos/...`, `https://pypi.org/pypi/<name>/json`), read by me on 2026-12-02. The READMEs, the `.pyi` and the Python
source named in the table were read through a summarising page fetch, **not opened in full**; a signature below is a signature that
fetch quoted. `pip show xgrammar llguidance syncode outlines-core` on this PC (Python 3.11.9): all four **not installed**. Installed
and relevant: `torch 2.14.0+cpu`, `transformers 5.14.1`, `tokenizers 0.22.2`, `jsonschema 4.26.0`, `numpy 2.4.6`, `pydantic 2.13.4`.
The MIP side (the 50 ms wait, the 248,320 rows, the 4B's tokens) is from
[`2026-12-01-mip-syntax-plan.md`](2026-12-01-mip-syntax-plan.md) section 1, which read it from the repo and the checkpoint.

---

## 1. What MIP needs from an engine

1. **Run in the Python service**, beside llama-server, so the mask is made where the plan is made and sent through the channel.
2. **A tokenizer given as data**: the 4B's `tokenizer.json` (248,070 entries) with the logit row at **248,320** (the 250 rows past the
   tokenizer are padding). A mask of the wrong width is a wrong mask.
3. **A viable-prefix check per token**: after each accepted token, which next tokens keep the text a prefix of the language; and, for
   the soft variant v1, whether each of the model's top-20 candidates is among them.
4. **Inside 50 ms** (`MIP_CHANNEL_MS`) with the socket and the encoding of the answer; the decode itself is about 27-44 ms a token per
   slot on the RTX 5060 Ti, so the mask must not be the slow part.
5. **Windows, Python 3.11**, a wheel and no compiler. **A small dependency footprint**: the service is not a model server.
6. For S4: **Python**, with its indentation (not a context-free feature).
7. **Licence permissive** (`AGENTS.md`, "Code from other projects"); a new dependency needs a conversation first.

A size fact that helps route (b): a full mask at 248,320 rows is **31,040 bytes as a bitset** (248,320 / 8; XGrammar's int32 buffer is
7,760 words, llguidance's `compute_bitmask` is "one bit per tokenizer word"). A binary bitset of 31 KB per token is a very different
cost from the "set of up to ~124k ids" the Syntax plan feared in JSON; the socket cost is still unmeasured.

## 2. The table

| | **XGrammar** | **llguidance** | **SynCode** | **outlines-core** | **llama.cpp GBNF** |
|---|---|---|---|---|---|
| Licence (GitHub / PyPI) | Apache-2.0 | MIT | MIT | Apache-2.0 | MIT (from the Syntax plan, `gh api`) |
| Latest (PyPI) / repo last push | 0.2.9 / 2026-12-01 | 1.9.1 / 2026-11-18 | 0.4.16 / 2026-01-19 | 0.2.14 / 2026-08-05 | engine, pinned `1deefcca3` |
| Windows, Py 3.11 wheel | **yes**, `cp311-cp311-win_amd64` (1.15 MB) | **yes**, `cp39-abi3-win_amd64` (2.88 MB; covers 3.11) | **no wheel**, sdist only, `<3.13` | **yes**, `cp311-cp311-win_amd64` | not a Python package |
| Required dependencies | `torch>=1.10`, `transformers>=4.38`, `apache-tvm-ffi`, `numpy`, `pydantic` (triton on Linux only) | **none** (`requires_dist` empty); `llguidance.hf` uses `transformers` only to read a HF tokenizer | `torch`, **`transformers==4.53.2`** (pinned; this PC has 5.14.1), `regex==2024.11.6`, `datasets`, `interegular`, `jsonschema`, `fire`, `tqdm` | none required (torch, numba, scipy only in its test extra) | none |
| Tokenizer given how | `TokenizerInfo(encoded_vocab: List[bytes] or List[str], vocab_type, *, vocab_size=, stop_token_ids=)`; so **a plain vocab list works**, and `from_huggingface(tok, vocab_size=)` | `LLTokenizer(str or wrapper, n_vocab=None, eos_token=None)`; `llguidance.hf.from_tokenizer(hf_tok, n_vocab=)` serialises the HF tokenizer's backend to JSON for it; does **not** read a bare `tokenizer.json` path in what I read | needs a HF tokenizer object (`tokenizer.get_vocab()` + `decode`); mask store keyed by tokenizer class name, grammar hash and `tokenizer.vocab_size` | `Vocabulary.from_pretrained(model)`, `Vocabulary(eos_token_id)` + `try_insert`, or from a map of str/bytes to ids | the model's own |
| **Padded logit row (248,320 vs 248,070)** | **documented**: `vocab_size` larger than the tokenizer's is the padding case, the bitmask has `vocab_size` bits | `n_vocab` exists; **what happens when it exceeds the real vocabulary is not documented** (test first) | not documented; keyed on the tokenizer's `vocab_size` (a TODO in the code warns the key is weak) | no padding parameter documented | n/a |
| Viable-prefix / mask API (Python) | `GrammarMatcher.accept_token(id) -> bool`, `fill_next_token_bitmask(bitmask, index)` (CPU int32), `rollback(n)`, `is_terminated`, `find_jump_forward_string`; `apply_token_bitmask_inplace` has a `cpu` backend | `LLMatcher.consume_token(id) -> bool`, `compute_bitmask() -> bytes`, `compute_logit_bias()`, `rollback(n)`, `validate_tokens`, `try_consume_tokens`, `is_accepting`, `deep_copy`; `LLInterpreter.compute_mask()` for the older path | `SyncodeLogitsProcessor` (HF `generate`) and `Syncode.infer()`; inside, `MaskStore.get_accept_mask(ParseResult) -> torch.bool` and `is_valid_prefix`. **No documented standalone use** | `Guide(Index)`: `get_state`, `get_tokens`, `advance(id)`, `is_finished`; `Index.allowed_tokens(state)` | applied by rejection inside the sampler (`common_sampler_sample`) |
| Rollback / copy of state | `rollback` (persistent stack); matcher state is in the service, so the hybrid 4B's recurrent state is not touched | `rollback`, `reset`, `deep_copy` | not documented | none documented (states are explicit, re-enter a state) | grammar stack inside the engine |
| Published mask time | under **40 µs** a token for JSON Schema and CFG JSON, under **200 µs** for XML and a Python DSL (Llama-3.1, ~128k vocab; arXiv 2411.15100 §4.1, read via the Syntax plan); 65.8 ms -> 0.018 ms in its ablation | about **50 µs** of one CPU core a token at 128k; a **full** mask for a typical JSON schema about **1.5 ms**; on JSONSchemaBench (2.5M tokens, 10k schemas) the average is **under 50 µs**, under 1 % of masks over 1 ms, 0.001 % over 10 ms, **all under 30 ms** | "as little as 10 % generation overhead" (Python, Go); **no per-mask figure**; mask store built offline, **380-603 s and 1.06-1.87 GB** (paper Table 5, via the Syntax plan; the code's own log says "more than 10 minutes") | no figure (the README only names a `make pybench` target) | README warns of slow sampling for some rules; no figure |
| Start-up cost | grammar compile (llguidance's README: "seconds to minutes" for XGrammar on some inputs; **a claim by a competitor**, not measured) | "negligible" (masks computed on the fly) | the mask store above, per (tokenizer, grammar) | index per (regex, vocabulary) | none |
| JSON Schema | yes (`compile_json_schema`, builtin JSON grammar) | yes, "a large subset" (`grammar_from_json_schema`); the unsupported keywords are not listed in what I read | yes (JSON grammar; the paper's set JSON-Mode-Eval) | schema to **regex** (`build_regex_from_schema`), so no recursion beyond the regex | yes (`json_schema` to GBNF) |
| General CFG | EBNF (`compile_grammar`) | Lark-like, Earley, embedded `%json` and regex | Lark-like EBNF, **LR(1)** | **regex only** | GBNF (backtracking parser) |
| **Python language** | **no grammar shipped** that I found; a user EBNF for Python would lack INDENT/DEDENT (offside rule is not context-free); the paper's "Python DSL" is a DSL, not Python | **no grammar shipped**; same offside-rule gap in a Lark-like syntax; its README says nothing on programming languages | **yes**: `python.lark`, `python_parser.py`, `incremental_parser.py`, indentation tracked apart from the CFG; also Go, SQL, Java, JSON | no | no (a GBNF Python grammar is not shipped as a complete one that I know of; not checked) |
| Mask applied where | in the service (CPU bitmask) **or** in the engine's sampler (it ships integrations for vLLM, SGLang, MLC, TensorRT-LLM) | in the service, or in the engine (it ships in llama.cpp via `-DLLAMA_LLGUIDANCE=ON`, SGLang, vLLM, mistral.rs) | service only in principle; **its code expects `torch` and an HF model loop** | in the service | the engine's sampler only |
| Fits "a block on, then off" | structural tags (`triggered_tags`: free text until a trigger, then a schema / grammar / `any_text`), hard | `LLMatcher` objects are made and dropped by the caller; **the caller** sets the block's start and end, as MIP does | by the caller's loop | by the caller | lazy grammar: on once triggered, never off (Syntax plan, from source) |

## 3. One paragraph per engine

**XGrammar** (Apache-2.0; `mlc-ai/xgrammar`; 2,034 stars; pushed 2026-12-01). The most complete answer to the width question:
`TokenizerInfo` takes a plain list of byte strings and a `vocab_size` that may exceed it, which is the 4B's 248,070 / 248,320 case, and
`fill_next_token_bitmask` writes a CPU int32 row with `apply_token_bitmask_inplace` having a CPU backend, so the whole thing runs in the
service. The published time is the lowest of the group (under 40 µs for JSON, under 200 µs for a Python DSL, on a ~128k vocabulary).
Its costs for MIP: `pip` pulls `torch` and `transformers` (this PC already has both, `torch` as the CPU build) and `apache-tvm-ffi`;
the grammar must be compiled before use (a cost no one here has measured on a 248k vocabulary); it has **no Python-language grammar**.
Its "structural tags" already do hard on/off inside a block per request, in the engine; MIP would use only the matcher.

**llguidance** (MIT; `guidance-ai/llguidance`; 927 stars; pushed 2026-11-18). Rust core, an abi3 Windows wheel of 2.9 MB with **no Python
dependencies**; the lightest to add to a service. `LLMatcher` gives `consume_token`, `compute_bitmask` (bytes, one bit per token),
`rollback`, `deep_copy`, `validate_tokens`. Its own README publishes the numbers closest to the 50 ms question: about 50 µs a token at
128k, about 1.5 ms for a full mask on a typical JSON schema, **a worst case under 30 ms on 2.5M masks**, and no start-up cost (the mask
is computed on the fly, an Earley parser). Open questions to test before trusting: how `n_vocab=248320` behaves against a 248,070-entry
tokenizer (padding is not documented), and that `from_tokenizer` takes a HF tokenizer object, not a path, so `tokenizers` or
`transformers` must load `tokenizer.json` first (both installed here). No Python-language grammar; Lark-like syntax with the same
offside-rule gap.

**SynCode** (MIT; `structuredllm/syncode`; 342 stars; last push 2026-01-19, the oldest of the group). The only one of the four with a
**Python grammar** (`python.lark`, `python_parser.py`, an incremental LR(1) parser with indentation tracked apart), which is S4. It is
also the heaviest to put in MIP's service: sdist only (no Windows wheel), `transformers==4.53.2` pinned against 5.14.1 here, masks are
`torch` boolean tensors, the mask store is built per (tokenizer, grammar) offline at 380-603 s and 1-2 GB in the paper (a 248k vocabulary
may be larger; not measured), and no documented standalone API: it is a logits processor for HF `generate`. Its parser classes may be
usable apart from the model loop (not verified: I read file names and one file's summary). Its published error numbers on Python are
useful for sizing, not as the 4B's rate.

**outlines-core** (Apache-2.0; `dottxt-ai/outlines-core`; 322 stars; pushed 2026-08-05). A Rust core with Windows wheels and no
dependencies, but **regex only** (`Index` from a regex and a vocabulary; JSON Schema becomes a regex). That cannot carry recursive JSON
or Python, and the Syntax plan's S1 (JSON that does not parse) already needs nesting. It publishes no timing. Listed because the task
named it: it does not fit S1-S4 as it stands.

**llama.cpp GBNF** (MIT; the engine's own). At the pinned `1deefcca3` the grammar is applied by rejection after sampling, runs inside
the engine, and its lazy-grammar form is "on once, never off again" and not applied under the reasoning-budget sampler (Syntax plan
section 3, read from source). It is the zero-build **comparison arm** for tool calls after the thinking, not a candidate for MIP's
service: the mask would live in the engine's sampler, outside the channel's records. llguidance can also be built into llama.cpp
(`-DLLAMA_LLGUIDANCE=ON`), which would put the same engine in the shim's process if route (b) ever moves the grammar there.

## 4. Recommendation for the advisor, not a decision

1. **For S1-S3 (JSON, JSON Schema, a tool call in the model's format): llguidance first, XGrammar second.** llguidance: MIT, a 2.9 MB
   abi3 Windows wheel, zero dependencies, a Python matcher with `compute_bitmask`, `rollback` and `deep_copy`, and the only published
   per-mask worst case (30 ms) that sits under the 50 ms wait. XGrammar is the fallback if llguidance's `n_vocab` padding fails the
   first test (it documents the padded case) or if its JSON Schema subset misses a keyword the beds use; it costs a `torch` +
   `transformers` + `apache-tvm-ffi` install (already mostly present here).
2. **For S4 (Python that does not parse): none of the three CFG engines ships a Python grammar except SynCode, and SynCode is the one
   that does not fit the service.** Two options for the advisor: (i) v0 (count only) needs no engine: the first token where a Python block
   leaves its language is found with Python's own `ast.parse` / `tokenize` on the text up to that token (the plan's oracle), with
   SY4's gate "0 valid prefixes read as broken" on generated valid texts; (ii) if a mask is wanted later, vendor SynCode's parser files
   (MIT, recorded in `third_party/`) without its mask store, after a spike shows they run standalone. Do not take SynCode as a
   dependency (pinned `transformers`, no wheel, `torch` masks, a mask store of minutes).
3. **Where the mask lives: the service, as a bitset.** At 248,320 rows it is 31 KB a token; the soft variant v1 does not need to send
   it at all, only to test the bits of the model's top-20 candidates (the `cand` signal) and answer with the few bans. This keeps the
   engine change to the protocol's "block plan" and no grammar in the shim.
4. **Do not use `outlines-core`** for S1-S4 (regex only). **Keep GBNF as the comparison arm.**
5. **Before the choice is final, one CPU spike (no GPU, no model, needs the developer's yes for a heavy CPU job like any test):** in a
   fresh venv, `pip install llguidance` (and `xgrammar` for the comparison), load the 4B's `tokenizer.json`, set the width to 248,320,
   and time `compute_bitmask` / `fill_next_token_bitmask` per token over the valid and the broken JSON of the SY4 gate texts; report
   the median, the 99th percentile and the maximum against 50 ms, plus the socket cost of a 31 KB frame. Nothing here is measured until
   then.

What this does not settle: whether route (b) is worth its protocol change at all (the Syntax plan's open question 6c); S5 and S3
skeleton forcing are route (a) and need no engine.

## 5. Sources

Read 2026-12-02. Metadata through `gh api` and the PyPI JSON API; documents through a summarising page fetch.

- XGrammar: https://github.com/mlc-ai/xgrammar ; https://pypi.org/pypi/xgrammar/json ;
  https://raw.githubusercontent.com/mlc-ai/xgrammar/main/python/xgrammar/tokenizer_info.py ;
  https://raw.githubusercontent.com/mlc-ai/xgrammar/main/python/xgrammar/matcher.py ;
  https://raw.githubusercontent.com/mlc-ai/xgrammar/main/docs/start/quick_start.md ; paper arXiv 2411.15100 (numbers via
  `2026-12-01-mip-syntax-plan.md` section 3, not reopened here)
- llguidance: https://github.com/guidance-ai/llguidance ; https://pypi.org/pypi/llguidance/json ;
  https://raw.githubusercontent.com/guidance-ai/llguidance/main/README.md ;
  https://raw.githubusercontent.com/guidance-ai/llguidance/main/python/llguidance/_lib.pyi ;
  https://raw.githubusercontent.com/guidance-ai/llguidance/main/python/llguidance/hf.py ;
  https://raw.githubusercontent.com/guidance-ai/llguidance/main/docs/syntax.md
- SynCode: https://github.com/structuredllm/syncode (also reachable as uiuc-focal-lab/syncode) ; https://pypi.org/pypi/syncode/json ;
  https://raw.githubusercontent.com/structuredllm/syncode/main/README.md ;
  https://raw.githubusercontent.com/structuredllm/syncode/main/syncode/mask_store/mask_store.py ; file listings of
  `syncode/larkm/grammars` and `syncode/parsers` (`python.lark`, `python_parser.py`, `incremental_parser.py`) through `gh api` ; paper
  arXiv 2403.01632 (via the Syntax plan)
- outlines-core: https://github.com/dottxt-ai/outlines-core ; https://pypi.org/pypi/outlines-core/json ;
  https://raw.githubusercontent.com/dottxt-ai/outlines-core/main/README.md
- llama.cpp GBNF and the MIP side: `docs/plans/2026-12-01-mip-syntax-plan.md` sections 1 and 3; `docs/plans/2026-11-12-mip-token-channel-design.md`
  (not reopened; the 50 ms and 248,320 figures are the Syntax plan's, read there)
- Local: `pip show xgrammar llguidance syncode outlines-core` (none installed), `pip list` (torch 2.14.0+cpu, transformers 5.14.1,
  tokenizers 0.22.2, jsonschema 4.26.0).

**Not done, said plainly:** no engine was installed or run; no speed was measured on the 4B's tokenizer; the READMEs and sources were
read by a summarising fetch, not in full; "no Python grammar shipped" for XGrammar and llguidance rests on a code search and the READMEs
saying nothing, not on a full read of their repositories; SynCode's standalone use of its parser is unverified.

---
---

# SY3: grammar engine ที่มีอยู่ เทียบสำหรับ MIP-Syntax (อ่านเอกสาร, 2026-12-02)

**สถานะ** เป็นการอ่านเอกสาร ไม่มีโค้ด ไม่ได้รัน ไม่ได้ติดตั้งอะไร ตอบรายการ SY3 ของ
[`2026-12-02-modules-master-plan.md`](2026-12-02-modules-master-plan.md): "เลือก grammar engine จากที่มีอยู่ (XGrammar, llguidance,
SynCode; แต่ละตัว permissive ตาม metadata ของ GitHub) ... เทียบที่: การตรวจ viable prefix ต่อ token ภายในเวลารอ 50 ms ของ channel,
ความกว้าง logit 248,320 แถว, mask เก็บใน service หรือใน shim" การเลือกเป็นของ advisor หัวข้อ 4 เป็น
คำแนะนำสำหรับ advisor ไม่ใช่การตัดสินใจ เอกสารนี้ไม่เปลี่ยนกฎใดของ MIP และไม่ใช่ผลลัพธ์: ไม่ได้รัน engine ใดบน tokenizer ของ 4B
ความเร็วทุกตัวด้านล่างเป็นตัวเลขที่โครงการเหล่านั้นเผยแพร่เอง บน tokenizer และเครื่องอื่น

**ใครตรวจอะไร** ไลเซนส์ รายการ wheel รายการ dependency และวันที่ของ repo เป็น metadata ของ GitHub และ PyPI เอง
(`gh api repos/...`, `https://pypi.org/pypi/<name>/json`) ที่ผมอ่านเมื่อ 2026-12-02 ส่วน README, `.pyi` และซอร์ส Python ที่ระบุในตาราง
อ่านผ่านตัวดึงหน้าเว็บที่สรุปให้ **ไม่ได้เปิดอ่านเต็ม** ลายเซ็นฟังก์ชันด้านล่างคือที่ตัวดึงนั้นยกมา `pip show xgrammar llguidance syncode outlines-core`
บนเครื่องนี้ (Python 3.11.9): ทั้งสี่ **ยังไม่ได้ติดตั้ง** ที่ติดตั้งอยู่และเกี่ยวข้อง: `torch 2.14.0+cpu`, `transformers 5.14.1`,
`tokenizers 0.22.2`, `jsonschema 4.26.0`, `numpy 2.4.6`, `pydantic 2.13.4` ฝั่ง MIP (เวลารอ 50 ms, 248,320 แถว, token ของ 4B) มาจาก
[`2026-12-01-mip-syntax-plan.md`](2026-12-01-mip-syntax-plan.md) หัวข้อ 1 ซึ่งอ่านจาก repo และ checkpoint

---

## 1. MIP ต้องการอะไรจาก engine

1. **รันใน Python service** ข้าง llama-server เพื่อให้ mask ถูกสร้างที่เดียวกับ plan และส่งผ่าน channel
2. **tokenizer ที่ส่งเข้าไปเป็นข้อมูล**: `tokenizer.json` ของ 4B (248,070 รายการ) กับแถว logit กว้าง **248,320** (250 แถวท้ายเป็น padding
   ไม่อยู่ใน tokenizer) mask ที่กว้างผิดคือ mask ที่ผิด
3. **ตรวจ viable prefix ต่อ token**: หลังรับแต่ละ token ว่า token ถัดไปตัวไหนยังทำให้ข้อความเป็น prefix ของภาษา และสำหรับ v1 แบบ soft
   ว่าตัวเลือก top-20 ของโมเดลตัวไหนอยู่ในนั้น
4. **ภายใน 50 ms** (`MIP_CHANNEL_MS`) รวม socket และการเข้ารหัสคำตอบ การถอดรหัสเองใช้ราว 27-44 ms ต่อ token ต่อ slot บน RTX 5060 Ti
   mask จึงต้องไม่เป็นส่วนที่ช้า
5. **Windows, Python 3.11** มี wheel ไม่ต้องคอมไพล์ **dependency น้อย** เพราะ service ไม่ใช่ model server
6. สำหรับ S4: **Python** พร้อม indentation (ไม่ใช่ฟีเจอร์ context-free)
7. **ไลเซนส์ permissive** (`AGENTS.md` หัวข้อ "Code from other projects") dependency ใหม่ต้องคุยก่อน

ข้อเท็จจริงเรื่องขนาดที่ช่วย route (b): mask เต็มที่ 248,320 แถวคือ **31,040 ไบต์แบบ bitset** (248,320 / 8; buffer int32 ของ XGrammar
คือ 7,760 word, `compute_bitmask` ของ llguidance คือ "หนึ่งบิตต่อหนึ่ง token") bitset ไบนารี 31 KB ต่อ token ต่างจาก "ชุดของ id สูงสุด
~124k ตัว" ที่แผน Syntax กังวลถ้าส่งเป็น JSON ต้นทุน socket ยังไม่ได้วัด

## 2. ตาราง

| | **XGrammar** | **llguidance** | **SynCode** | **outlines-core** | **llama.cpp GBNF** |
|---|---|---|---|---|---|
| ไลเซนส์ | Apache-2.0 | MIT | MIT | Apache-2.0 | MIT (จากแผน Syntax, `gh api`) |
| รุ่นล่าสุด (PyPI) / push ล่าสุด | 0.2.9 / 2026-12-01 | 1.9.1 / 2026-11-18 | 0.4.16 / 2026-01-19 | 0.2.14 / 2026-08-05 | engine, ล็อก `1deefcca3` |
| wheel Windows, Py 3.11 | **มี** `cp311-cp311-win_amd64` (1.15 MB) | **มี** `cp39-abi3-win_amd64` (2.88 MB; ครอบ 3.11) | **ไม่มี wheel** มีแต่ sdist, `<3.13` | **มี** `cp311-cp311-win_amd64` | ไม่ใช่แพ็กเกจ Python |
| dependency ที่ต้องมี | `torch>=1.10`, `transformers>=4.38`, `apache-tvm-ffi`, `numpy`, `pydantic` (triton เฉพาะ Linux) | **ไม่มี** (`requires_dist` ว่าง); `llguidance.hf` ใช้ `transformers` แค่อ่าน tokenizer ของ HF | `torch`, **`transformers==4.53.2`** (ล็อกเวอร์ชัน; เครื่องนี้ 5.14.1), `regex==2024.11.6`, `datasets`, `interegular`, `jsonschema`, `fire`, `tqdm` | ไม่มีที่จำเป็น (torch, numba, scipy อยู่ใน test extra เท่านั้น) | ไม่มี |
| ส่ง tokenizer อย่างไร | `TokenizerInfo(encoded_vocab: List[bytes] หรือ List[str], vocab_type, *, vocab_size=, stop_token_ids=)` จึง **ส่ง vocab list เปล่า ๆ ได้** และมี `from_huggingface(tok, vocab_size=)` | `LLTokenizer(str หรือ wrapper, n_vocab=None, eos_token=None)`; `llguidance.hf.from_tokenizer(hf_tok, n_vocab=)` แปลง backend ของ HF tokenizer เป็น JSON ส่งให้; **ไม่** อ่านพาธ `tokenizer.json` ตรง ๆ ในส่วนที่ผมอ่าน | ต้องการ tokenizer object ของ HF (`get_vocab()` + `decode`); mask store ใช้ชื่อคลาส tokenizer, hash ของ grammar และ `tokenizer.vocab_size` เป็นคีย์ | `Vocabulary.from_pretrained(model)`, `Vocabulary(eos_token_id)` + `try_insert` หรือจาก map ของ str/bytes ไป id | ของโมเดลเอง |
| **แถว logit ที่ padding (248,320 กับ 248,070)** | **มีเอกสาร**: `vocab_size` ที่ใหญ่กว่า tokenizer คือกรณี padding และ bitmask มี `vocab_size` บิต | มี `n_vocab` แต่ **ไม่มีเอกสารว่าถ้ามากกว่าคลังจริงจะเกิดอะไร** (ต้องทดสอบก่อน) | ไม่มีเอกสาร; คีย์อิง `vocab_size` ของ tokenizer (มี TODO ในโค้ดว่าคีย์นี้อ่อน) | ไม่มีพารามิเตอร์ padding ในเอกสาร | - |
| API ตรวจ viable prefix / mask (Python) | `GrammarMatcher.accept_token(id) -> bool`, `fill_next_token_bitmask(bitmask, index)` (int32 บน CPU), `rollback(n)`, `is_terminated`, `find_jump_forward_string`; `apply_token_bitmask_inplace` มี backend `cpu` | `LLMatcher.consume_token(id) -> bool`, `compute_bitmask() -> bytes`, `compute_logit_bias()`, `rollback(n)`, `validate_tokens`, `try_consume_tokens`, `is_accepting`, `deep_copy`; `LLInterpreter.compute_mask()` เป็นทางเก่า | `SyncodeLogitsProcessor` (ใน `generate` ของ HF) กับ `Syncode.infer()`; ข้างในมี `MaskStore.get_accept_mask(ParseResult) -> torch.bool` และ `is_valid_prefix` **ไม่มีเอกสารเรื่องใช้แยกเดี่ยว** | `Guide(Index)`: `get_state`, `get_tokens`, `advance(id)`, `is_finished`; `Index.allowed_tokens(state)` | ใช้แบบ rejection ใน sampler (`common_sampler_sample`) |
| rollback / copy state | `rollback` (persistent stack); state ของ matcher อยู่ใน service จึงไม่แตะ recurrent state ของ 4B แบบ hybrid | `rollback`, `reset`, `deep_copy` | ไม่มีเอกสาร | ไม่มี (state เป็นค่าชัดเจน กลับเข้า state เดิมได้) | stack ของ grammar ใน engine |
| เวลา mask ที่เผยแพร่ | ต่ำกว่า **40 µs** ต่อ token สำหรับ JSON Schema และ CFG JSON, ต่ำกว่า **200 µs** สำหรับ XML และ Python DSL (Llama-3.1, vocab ~128k; arXiv 2411.15100 §4.1 อ่านผ่านแผน Syntax); ablation 65.8 ms -> 0.018 ms | ราว **50 µs** ของ CPU หนึ่ง core ต่อ token ที่ 128k; mask **เต็ม** ของ JSON schema ทั่วไปราว **1.5 ms**; บน JSONSchemaBench (2.5M token, 10k schema) ค่าเฉลี่ย **ต่ำกว่า 50 µs**, ต่ำกว่า 1 % ของ mask เกิน 1 ms, 0.001 % เกิน 10 ms, **ทั้งหมดไม่เกิน 30 ms** | "overhead ต่ำสุด 10 %" (Python, Go); **ไม่มีตัวเลขต่อ mask**; mask store สร้างออฟไลน์ **380-603 วินาที และ 1.06-1.87 GB** (ตาราง 5 ของเปเปอร์ ผ่านแผน Syntax; log ในโค้ดเขียนว่า "more than 10 minutes") | ไม่มีตัวเลข (README แค่ชี้ไปที่ `make pybench`) | README เตือนว่าบางกฎ sample ช้า ไม่มีตัวเลข |
| ต้นทุนเริ่มต้น | compile grammar (README ของ llguidance: "วินาทีถึงนาที" ของ XGrammar ในบางอินพุต; **คำของคู่แข่ง** ไม่ได้วัด) | "น้อยมาก" (คำนวณ mask สด) | mask store ข้างบน ต่อ (tokenizer, grammar) | index ต่อ (regex, vocabulary) | ไม่มี |
| JSON Schema | มี (`compile_json_schema`, grammar JSON ในตัว) | มี "ส่วนย่อยขนาดใหญ่" (`grammar_from_json_schema`); keyword ที่ไม่รองรับไม่ได้ระบุในส่วนที่ผมอ่าน | มี (grammar JSON; ชุด JSON-Mode-Eval ของเปเปอร์) | schema แปลงเป็น **regex** (`build_regex_from_schema`) จึงไม่มี recursion เกินที่ regex ทำได้ | มี (`json_schema` เป็น GBNF) |
| CFG ทั่วไป | EBNF (`compile_grammar`) | แบบ Lark, Earley, ฝัง `%json` และ regex | แบบ Lark, **LR(1)** | **regex เท่านั้น** | GBNF (parser แบบ backtracking) |
| **ภาษา Python** | **ไม่มี grammar ในตัว** เท่าที่เจอ; EBNF Python ที่ผู้ใช้เขียนจะขาด INDENT/DEDENT (กฎ offside ไม่ใช่ context-free); "Python DSL" ในเปเปอร์คือ DSL ไม่ใช่ Python | **ไม่มี grammar ในตัว**; ช่องว่าง offside เดียวกัน README ไม่พูดถึงภาษาโปรแกรม | **มี**: `python.lark`, `python_parser.py`, `incremental_parser.py` ตาม indentation แยกจาก CFG; มี Go, SQL, Java, JSON ด้วย | ไม่มี | ไม่มี (grammar Python ครบชุดไม่ได้มากับ engine เท่าที่รู้; ไม่ได้ตรวจ) |
| ใช้ mask ที่ไหน | ใน service (bitmask บน CPU) **หรือ** ใน sampler ของ engine (มี integration กับ vLLM, SGLang, MLC, TensorRT-LLM) | ใน service หรือใน engine (มาใน llama.cpp ผ่าน `-DLLAMA_LLGUIDANCE=ON`, SGLang, vLLM, mistral.rs) | ในหลักการคือ service เท่านั้น; **โค้ดคาดหวัง `torch` และลูปโมเดลของ HF** | ใน service | sampler ของ engine เท่านั้น |
| เข้ากับ "เปิดในบล็อก แล้วปิด" | structural tags (`triggered_tags`: ข้อความอิสระจนเจอ trigger แล้วเข้า schema / grammar / `any_text`) แบบ hard | **ผู้เรียก** สร้างและทิ้ง `LLMatcher` เอง จึงกำหนดต้น-ปลายบล็อกเองเหมือนที่ MIP ทำ | ตามลูปของผู้เรียก | ตามผู้เรียก | lazy grammar: เปิดแล้วไม่ปิดอีก (แผน Syntax, จากซอร์ส) |

## 3. หนึ่งย่อหน้าต่อ engine

**XGrammar** (Apache-2.0; `mlc-ai/xgrammar`; 2,034 ดาว; push 2026-12-01) ตอบเรื่องความกว้างได้สมบูรณ์ที่สุด: `TokenizerInfo` รับรายการ byte
string เปล่า ๆ กับ `vocab_size` ที่มากกว่าได้ ซึ่งตรงกับกรณี 248,070 / 248,320 ของ 4B และ `fill_next_token_bitmask` เขียนแถว int32 บน CPU
โดย `apply_token_bitmask_inplace` มี backend CPU ทั้งหมดจึงรันใน service ได้ เวลาที่เผยแพร่ต่ำสุดในกลุ่ม (ต่ำกว่า 40 µs สำหรับ JSON ต่ำกว่า 200 µs
สำหรับ Python DSL บน vocab ~128k) ต้นทุนสำหรับ MIP: `pip` ดึง `torch`, `transformers` และ `apache-tvm-ffi` (เครื่องนี้มี torch กับ transformers
แล้ว torch เป็นรุ่น CPU) ต้อง compile grammar ก่อนใช้ (ยังไม่มีใครวัดบน vocab 248k) และ **ไม่มี grammar ภาษา Python** "structural tags" ของมัน
ทำ on/off แบบ hard ในบล็อกต่อ request ใน engine อยู่แล้ว MIP จะใช้เฉพาะ matcher

**llguidance** (MIT; `guidance-ai/llguidance`; 927 ดาว; push 2026-11-18) แกนเป็น Rust, wheel abi3 ของ Windows ขนาด 2.9 MB **ไม่มี dependency ของ Python**
เบาที่สุดที่จะเติมเข้า service `LLMatcher` มี `consume_token`, `compute_bitmask` (bytes หนึ่งบิตต่อ token), `rollback`, `deep_copy`, `validate_tokens`
README ของมันเผยแพร่ตัวเลขที่ใกล้คำถาม 50 ms ที่สุด: ราว 50 µs ต่อ token ที่ 128k, mask เต็มของ JSON schema ทั่วไปราว 1.5 ms, **กรณีแย่สุดไม่เกิน
30 ms จาก mask 2.5 ล้านตัว** และไม่มีต้นทุนเริ่มต้น (คำนวณ mask สด ด้วย parser แบบ Earley) คำถามที่ต้องทดสอบก่อนไว้ใจ: `n_vocab=248320` ทำงานอย่างไรกับ tokenizer
248,070 รายการ (ไม่มีเอกสารเรื่อง padding) และ `from_tokenizer` รับ HF tokenizer object ไม่ใช่พาธ จึงต้องให้ `tokenizers` หรือ `transformers` โหลด `tokenizer.json`
ก่อน (ติดตั้งทั้งคู่แล้วที่นี่) ไม่มี grammar ภาษา Python; ไวยากรณ์แบบ Lark มีช่องว่าง offside เดียวกัน

**SynCode** (MIT; `structuredllm/syncode`; 342 ดาว; push ล่าสุด 2026-01-19 เก่าสุดในกลุ่ม) เป็นตัวเดียวในสี่ตัวที่มี **grammar Python**
(`python.lark`, `python_parser.py`, parser LR(1) แบบ incremental ตาม indentation แยกต่างหาก) ซึ่งคือ S4 แต่ก็หนักที่สุดที่จะใส่ใน service ของ MIP:
มีแต่ sdist (ไม่มี wheel Windows), ล็อก `transformers==4.53.2` ขณะที่เครื่องนี้ 5.14.1, mask เป็น tensor bool ของ `torch`, mask store สร้างต่อ
(tokenizer, grammar) ออฟไลน์ 380-603 วินาที และ 1-2 GB ตามเปเปอร์ (vocab 248k อาจใหญ่กว่า ไม่ได้วัด) และไม่มีเอกสาร API ที่ใช้เดี่ยว: เป็น logits processor
ของ `generate` ใน HF คลาส parser อาจใช้แยกจากลูปโมเดลได้ (ยังไม่ได้ตรวจ: ผมอ่านแค่ชื่อไฟล์กับสรุปไฟล์เดียว) ตัวเลข error บน Python ที่เผยแพร่ใช้ประเมินขนาดได้
ไม่ใช่อัตราของ 4B

**outlines-core** (Apache-2.0; `dottxt-ai/outlines-core`; 322 ดาว; push 2026-08-05) แกน Rust มี wheel Windows ไม่มี dependency แต่ **รองรับแค่ regex**
(`Index` จาก regex กับ vocabulary; JSON Schema กลายเป็น regex) จึงรับ JSON ที่ซ้อนกันแบบ recursive หรือ Python ไม่ได้ ขณะที่ S1 ของแผน Syntax (JSON ที่ parse
ไม่ผ่าน) ต้องการการซ้อนอยู่แล้ว ไม่มีตัวเลขเวลา ใส่ไว้เพราะโจทย์ระบุชื่อ: ไม่เข้ากับ S1-S4 ตามที่เป็นอยู่

**llama.cpp GBNF** (MIT; ของ engine เอง) ที่ commit `1deefcca3` grammar ใช้แบบ rejection หลัง sample ทำงานใน engine และ lazy grammar "เปิดครั้งเดียวไม่ปิดอีก"
กับไม่ถูกใช้ขณะ reasoning-budget sampler ทำงาน (แผน Syntax หัวข้อ 3 อ่านจากซอร์ส) เป็น **comparison arm** ที่ไม่ต้อง build สำหรับ tool call หลัง thinking
ไม่ใช่ตัวเลือกของ service ของ MIP เพราะ mask จะอยู่ใน sampler ของ engine นอกบันทึกของ channel llguidance build เข้า llama.cpp ได้เช่นกัน (`-DLLAMA_LLGUIDANCE=ON`)
ซึ่งจะวาง engine ตัวเดียวกันไว้ใน process ของ shim ถ้า route (b) ย้าย grammar ไปที่นั่น

## 4. คำแนะนำสำหรับ advisor ไม่ใช่การตัดสินใจ

1. **สำหรับ S1-S3 (JSON, JSON Schema, tool call ในรูปแบบของโมเดล): llguidance ก่อน XGrammar เป็นตัวสอง** llguidance: MIT, wheel abi3 2.9 MB สำหรับ Windows,
   ไม่มี dependency, matcher ของ Python มี `compute_bitmask`, `rollback`, `deep_copy` และเป็นตัวเดียวที่เผยแพร่กรณีแย่สุดต่อ mask (30 ms) ที่ต่ำกว่าเวลารอ 50 ms
   XGrammar เป็นทางสำรองถ้า padding `n_vocab` ของ llguidance ไม่ผ่านการทดสอบแรก (XGrammar มีเอกสารกรณี padding) หรือ JSON Schema ส่วนย่อยของ llguidance ขาด keyword ที่ชุดทดสอบใช้
   ราคาคือติดตั้ง `torch` + `transformers` + `apache-tvm-ffi` (มีเกือบครบแล้วที่นี่)
2. **สำหรับ S4 (Python ที่ parse ไม่ผ่าน): ในสาม CFG engine มีแค่ SynCode ที่มี grammar Python และ SynCode คือตัวที่ไม่เข้ากับ service** มีสองทางให้ advisor:
   (i) v0 (นับอย่างเดียว) ไม่ต้องมี engine: หา token แรกที่บล็อก Python ออกจากภาษาด้วย `ast.parse` / `tokenize` ของ Python เองบนข้อความถึง token นั้น (oracle ของแผน)
   โดย gate ของ SY4 "อ่าน prefix ที่ถูกต้องว่าเสีย 0" บนข้อความถูกต้องที่สร้างขึ้น; (ii) ถ้าภายหลังต้องการ mask ให้ vendor ไฟล์ parser ของ SynCode (MIT บันทึกใน `third_party/`)
   โดยไม่เอา mask store หลังจาก spike แสดงว่ารันเดี่ยวได้ อย่าเอา SynCode เป็น dependency (ล็อก `transformers`, ไม่มี wheel, mask เป็น `torch`, mask store หลายนาที)
3. **mask อยู่ที่ service แบบ bitset** ที่ 248,320 แถวคือ 31 KB ต่อ token; v1 แบบ soft ไม่ต้องส่งมันเลย แค่ทดสอบบิตของ top-20 ของโมเดล (สัญญาณ `cand`) แล้วตอบด้วย ban
   ไม่กี่ตัว ทำให้ engine เปลี่ยนแค่ "block plan" ของโปรโตคอล และไม่มี grammar ใน shim
4. **ไม่ใช้ `outlines-core`** สำหรับ S1-S4 (regex เท่านั้น) **เก็บ GBNF เป็น comparison arm**
5. **ก่อนเลือกขั้นสุดท้าย มี spike บน CPU หนึ่งงาน (ไม่ใช้ GPU ไม่ใช้โมเดล และเหมือนทุกการทดสอบ ต้องรอคำว่า yes ของผู้พัฒนาสำหรับงาน CPU หนัก):** ใน venv ใหม่
   `pip install llguidance` (และ `xgrammar` เพื่อเทียบ) โหลด `tokenizer.json` ของ 4B ตั้งความกว้าง 248,320 แล้วจับเวลา `compute_bitmask` / `fill_next_token_bitmask` ต่อ token
   บน JSON ที่ถูกและที่พังจากข้อความ gate ของ SY4 รายงาน median, เปอร์เซ็นไทล์ที่ 99 และค่าสูงสุดเทียบกับ 50 ms พร้อมต้นทุน socket ของ frame 31 KB
   จนกว่าจะถึงตอนนั้น ไม่มีอะไรที่นี่ที่วัดแล้ว

สิ่งที่นี่ไม่ตัดสิน: route (b) คุ้มกับการเปลี่ยนโปรโตคอลหรือไม่ (คำถามข้อ 6c ของแผน Syntax); S5 และการบังคับโครง S3 เป็น route (a) ไม่ต้องใช้ engine

## 5. แหล่งที่มา

อ่านเมื่อ 2026-12-02 metadata ผ่าน `gh api` และ PyPI JSON API; เอกสารผ่านตัวดึงหน้าเว็บที่สรุปให้ URL ทั้งหมดอยู่ในหัวข้อ Sources ของฉบับภาษาอังกฤษด้านบน (XGrammar, llguidance, SynCode,
outlines-core, แผน Syntax, `pip show` / `pip list` ในเครื่อง)

**ที่ยังไม่ได้ทำ พูดตรง ๆ:** ไม่ได้ติดตั้งหรือรัน engine ใด; ไม่ได้วัดความเร็วบน tokenizer ของ 4B; README และซอร์สอ่านผ่านตัวดึงที่สรุปให้ ไม่ได้อ่านเต็ม;
"ไม่มี grammar Python ในตัว" ของ XGrammar และ llguidance อิงการค้นโค้ดกับ README ที่ไม่พูดถึง ไม่ใช่การอ่าน repo เต็ม; การใช้ parser ของ SynCode แบบเดี่ยวยังไม่ได้ตรวจ
