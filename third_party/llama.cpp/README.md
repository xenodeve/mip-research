# llama.cpp: the MIP token channel patch

`mip-channel.patch` applies to llama.cpp at commit `1deefcca395743049c3820ab8f9b15043f3e9446` (https://github.com/ggml-org/llama.cpp,
MIT). On this PC it is the branch `mip-channel` of `C:/AI/llama.cpp` (commits `704279085`, `eae8e9a01`), built by `scripts/pc/build-w4a8-mip.cmd` into
`build-w4a8-mip` (sm_89 only, the flags of `build-w4a8`). Build label: **4B NVFP4 W4A8 · llama.cpp+MIP · PC layer**.

What it adds (design: `docs/plans/2026-11-12-mip-token-channel-design.md`):
- `common/mip-channel.{h,cpp}`: a `llama_sampler` at the head of the sampling chain that streams every accepted token of a request to the
  MIP service (loopback socket, `MIP_CHANNEL=host:port`) and applies the plans it returns (only the tokens of a value's tokenizations
  allowed at a step; a ban of digits for one step after it). Off unless the request carries `mip_id`; with the service unreachable or a
  plan late (`MIP_CHANNEL_MS`, default 50) the request goes on unsteered. `MIP_CHANNEL_PROBS` (default 8, 0 = off): the top tokens sent
  with each ask (below). An exception inside the shim is logged and turns that request's
  shim passive.
- `common_params_sampling::mip_id` and the server request field `mip_id` (`tools/server/server-schema.cpp`).
- `ws2_32` linked into `llama-common` on Windows.

To apply elsewhere: `git -C <llama.cpp> checkout 1deefcca3 && git -C <llama.cpp> apply <this dir>/mip-channel.patch`.

## Protocol (2026-11-25: S1 probabilities, S4 bias, S5 back)

One JSON object a line. Every field added on 2026-11-25 is optional in both directions: an old shim against the new service and the new
shim against an old service both run as before.

| Message | Fields | Since |
|---|---|---|
| service -> shim `hello` | `triggers`, `think_close`, `number_start` | phase 1 |
| shim -> service `open` | `mip_id`, `slot`, **`n_prompt`** (the prompt's length; until 2026-11-25 the prompt itself, which the service never read: a long answer made the open about 150 kB, and the service reads the open before the request's seq 0 ask, preflight c8); **`probs`** (k, the shim's `MIP_CHANNEL_PROBS`, default 8, 0 = off), **`caps`** (what the shim can apply: `["bias","dag_bias"]`) | probs, caps: 2026-11-25 |
| shim -> service `tok`, `ask` | as before | phase 1 |
| shim -> service **`dist`** | `slot`, `seq`, `top`: `[[id, p], ...]`, the k most probable tokens, highest first | 2026-11-25 |
| service -> shim `plan` | `slot`, `seq`, `dag`, `after_ban`, `soft`; **`bias`** (`[[[id, b], ...] per step]`), **`dag_bias`** (b > 0), **`back`** (n) | bias, dag_bias, back: 2026-11-25 |

**S1, the distribution with every ask: what was chosen and its cost.** The ask is sent at `accept` of the trigger, when the logits of the
step the plan acts on do not exist yet; they exist at the next `apply`, where the shim already waits for the plan. So the smallest change
is: at that `apply`, before anything is applied, the shim sends `dist` for the awaited seq, then waits as before. The service still
computes the plan at the ask (overlapped with the GPU's decode, as before) and holds it until the `dist` arrives; then
`Planner.on_dist(plan, top)` may keep it, replace it or withhold it (S3's decision point; today it keeps it), the plan's Rollout event
gets `dist_rank` (1-based rank of the best-ranked token the plan allows first, `None` when none is in the top k), `dist_p`,
`dist_p_allowed` (the allowed first tokens' summed probability in the top k) and `dist_top`, and the plan is sent. A resumed plan keeps
the first request's numbers. `p` is a softmax over the logits as the shim receives them: at the head of the chain, after only the
reasoning-budget sampler (a no-op without `--reasoning-budget`), before penalties, temperature and every filter, so it is the model's
distribution at temperature 1, not the sampled one. Cost: (a) in the shim, at asks only (trigger tokens and each request's first sample),
two passes over the vocabulary (max with a k-heap, then the exp sum; ~248k floats on Qwen3.5) and one line on the socket, estimated well
under 1 ms on the server's thread, not measured; (b) on the plan's path, the service's reply now leaves after the `dist` instead of at the
ask: one more loopback hop and the service's handling of a line inside the shim's wait (`MIP_CHANNEL_MS`), where before a plan built
faster than the decode was already waiting. The plan's computation itself stays overlapped. With `MIP_CHANNEL_PROBS=0` the wire is
exactly the old one.

**S4, a soft bias.** `bias`: per step from the plan's first sample, token id -> a finite logit added (a `-inf` the plan set stays `-inf`);
a plan message with `bias` replaces the bias before it, one without the key leaves it; cleared at `</think>` (MIP steers only in the
thinking) and at reset. `dag` may be null for a bias alone. `dag_bias` > 0 turns the DAG into a boost: at each node the allowed tokens get
`+dag_bias`, nothing is banned, and a token off the DAG ends the plan (the service counts it `declined`, not `dropped`); a resumed plan
keeps its boost. This is what the design's first experiment needs (force against `--logit-value` +8 at the same positions). The service
sends `bias`, `dag_bias` or `back` only to a shim whose `caps` name it; otherwise the plan is refused (counted `refused`, the event marked
`refused: [...]`) and `dag: null` is sent, so an old shim never applies half a plan (a boost read as a force).

**S5, rolling a slot back inside one request: blocked; not in the patch.** `back` exists in the protocol and `Plan`, and no shim declares
it, so the service refuses every back plan and the driver keeps its request path (end the request, cut, resume). What blocks it, read
against `1deefcca3`:
1. *The sampler has no handle on the slot.* `llama_sampler_i` gets the candidates and the accepted ids. The slot's tokens
   (`server_slot::prompt.tokens`), the next token to decode (`slot.sampled`, added at `prompt.tokens.pos_next()` by
   `handle_last_sampled_token`), `generated_tokens`, `generated_text`, `n_sent_text`, `stats.n_gen` and the stop state all live in
   `server_slot` (`tools/server/server-context.cpp`). A rollback is server code, not a sampler's.
2. *The memory cannot drop a suffix for this model.* Qwen3.5-4B is hybrid (Gated DeltaNet recurrent layers with attention).
   `llama_memory_recurrent::seq_rm(seq, p0 > 0, -1)` succeeds only for a rollback of at most `n_rs_seq` tokens (per-token state
   snapshots); `n_rs_seq` comes from `params.speculative.need_n_rs_seq()`, 0 unless a speculative type that needs it is on (the locked
   config runs none; `llama-context.cpp` also clamps it to 0 for an arch without `llm_arch_supports_rs_rollback`). With 0 it returns false,
   and `common_memory::seq_rm` aborts the process on a false. So "remove the last n tokens" through `seq_rm` would kill llama-server.
3. *The server's own rollbacks show what it takes.* The speculative verify path (`post_decode`) restores `slot.spec_ckpt` (the recurrent
   part saved with `LLAMA_STATE_SEQ_FLAGS_PARTIAL_ONLY` before the draft), then `seq_rm(slot.id, ckpt.pos_max + 1, -1)`,
   `prompt.tokens.keep_first(ckpt.n_tokens)` and `common_sampler_copy` from a saved clone; a new request matches the common prefix,
   restores the nearest `slot.prompt.checkpoints` entry (made during prompt processing only) and decodes the rest again. Today's cut is
   that second path.

The smallest server hook, not built: (a) when the shim sends an ask (a trigger token), the server saves the slot's partial state as a
`common_prompt_checkpoint` (as `create_checkpoint` does at prompt time), so a step back has a state at or before its target; (b) a call
`mip_channel_take_back(chain) -> n` after `common_sampler_accept` in `post_decode`; when n > 0 and the target is at or after that
checkpoint: `load_tgt(PARTIAL_ONLY)`, `seq_rm(slot.id, ckpt.pos_max + 1, -1)` (no partial recurrent removal: the restored cell ends at
`pos_max`), `keep_first(ckpt.n_tokens)`, the kept tokens between the checkpoint and the target decoded again as one batch (ids known, as
the speculative replay does), `generated_tokens`/`generated_text`/`generated_token_probs`/`stats.n_gen` trimmed, the shim's own counters
moved back, and the service told the new position. Safe only for non-streamed requests (tir4b's `/completion` is not streamed; a streamed
client already has the text). Cost to measure: one partial-state copy per trigger (`llama_state_seq_get_size_ext(.., PARTIAL_ONLY)`) and
the replay of at most one trigger-to-trigger stretch, against the 218-277 ms pause of a stop and resume. The other road, `n_rs_seq` > 0,
pays per-token snapshots on every step (`docs/benchmarks.md`: the MTP drafter on this hybrid model read a third slower) and reaches back at
most `n_rs_seq` tokens.

**Checked without a server.** `shim-harness.cpp` links the shim's own translation unit (`common/mip-channel.cpp` from the patch) with
stubs of `llama_sampler_init` and the log, and drives it like the head of a sampling chain over a 64-id vocabulary;
`tools/test_mip_shim_harness.py` runs it against the real `ChannelService` (dist before the plan and its numbers, a forced value, a
one-step bias, a boost the model leaves, `back` refused, `MIP_CHANNEL_PROBS=0`). Built with MSVC 14.50 against `1deefcca3`'s headers on
2026-11-25: all pass. It does not check llama-server itself: what only a smoke run can (below).

**For the smoke run on the real server** (gate 1 again: MIP off = stock): the patch applies and builds; with `mip_id` absent the tokens equal
the stock build's (greedy and seeded); with `mip_id` and no plan, the same tokens with `probs` on (the `dist` must change nothing);
`cur_p` at the shim is the whole vocabulary in id order (the index fast path of `find_tok`; a scan otherwise), checked by the `dist_top`
ids against `n_probs` of the same position; the per-ask cost of `send_dist` on 248k logits, and the plan's wait (llama.log "no plan for
slot" count) with probs on against off; a `dag_bias` plan moves the value's tokens' probability by the boost and bans nothing; the server
exits cleanly (below).

**Fixed on 2026-11-25:** the process-wide connection was a function-local static whose destructor, at a normal exit, destroyed a joinable
reader `std::thread` and so called `std::terminate` (the harness exited 0xC0000409 with the old code); it is now never destroyed.

## The engine's signals (2026-11-25; record only)

Added to `common/mip-channel.{h,cpp}` and one call in `common/sampling.cpp` (`mip_channel_set_seed` after the chain is built). All off
by default: with `MIP_CHANNEL_SIGNALS` unset the shim's wire and its effect on the logits are byte for byte the ones above
(`scripts/pc/signal_bench.py parity`: the harness built from the patch before and after, 7 of 7 scenarios identical in stdout and in
both directions of the socket). Messages and the service's side: `docs/plans/2026-11-12-mip-token-channel-design.md`, "The engine's
signals".

| Signal | Switched on by | What the shim sends | Built |
|---|---|---|---|
| `tokprob` (point 2) | `MIP_CHANNEL_SIGNALS=tokprob`, `MIP_CHANNEL_TOKPROB_K` (default 4, at most 64) | every `tok` gains `p`, `h`, `top` and, after a `watch` from the service, `w`; open gains `sig`, `tpk`, caps `watch` | yes |
| `cand` (point 3) | `MIP_CHANNEL_SIGNALS=cand` | at a plan's step or an awaited `dist`: `cand` (survivors after the whole chain, the drawn token's p, each allowed token's p or null); open gains `seed` | yes |
| `draft` (point 6) | `MIP_CHANNEL_SIGNALS=draft` | `draft` from `mip_channel_note_draft(smpl, draft, n, n_accepted)` | the function, yes; **no call site in llama-server** |
| `router` (point 7) | (not in the shim) | `tok` + `r`, `rs`, open + `moe`, only on a model whose metadata has `<arch>.expert_count` > 0 | **no**: designed (master plan S17) |

How they are read:
- *tokprob*: at `apply`, before any plan: one pass over the candidates (copied by id into a float array, the max, the top k), one over
  the copy (the softmax's normaliser and entropy; a logit more than 24 below the max is left out, < 1e-5 of the mass on 248,320 ids; a
  polynomial `exp`). The chosen token's p is read at `accept` from the copy. Measured in the shim harness on this PC's CPU,
  248,320 ids, 300 steps: +0.50 ms a token with peaked logits, +1.6 ms when every logit is within 20 of the max; +111 B a `tok`
  line at k 4 (143.5 B against 32.2 B), +189 B at k 8.
- *cand*: the shim keeps the array pointer `apply` received (`common_sampler::cur_p`, which the rest of the chain truncates, scales and
  draws on in place) and reads it at `accept`: the entries with p > 0, `selected`. Only when `data[selected].id` is the accepted token;
  otherwise (a backend sampler, a grammar resample) nothing is sent.
- *draft*: llama-server verifies drafts in `common_sampler_sample_and_accept_n` (`server-context.cpp`, speculative "sample and
  accept"); the shim sees the verified logits and the accepted tokens, never the draft. The designed call: after `accepted` is known,
  `mip_channel_note_draft(llama_sampler_chain_get(common_sampler_get(slot.smpl.get()), 0), draft.data(), draft.size(), accepted.size() - 1)`
  (copy the draft before it is moved). Not built: with MIP on a hybrid model, a partial acceptance restores `spec_ckpt` and replays
  tokens the shim already streamed, and `common_sampler_copy` from the saved clone turns the shim passive; that needs fixing first.
- *router*: see master plan S17 for the files, the functions and the tensor names (`ffn_moe_topk-<il>`, `ffn_moe_weights-<il>`).

The harness (`shim-harness.cpp`) gained `HARNESS_TOPK` (the rest of a chain on the same array, for `cand`), `HARNESS_DRAFT_AT` (a fake
drafter) and a `bench` mode; with none set it prints what it printed before. `tools/test_mip_shim_harness.py` checks tokprob against
the softmax of the fake logits, cand against a top-3 chain, and the fake drafter's note (9 of 9 with MSVC 19.50 on 2026-11-25).
`git apply --check` passes on `1deefcca3`; `common/sampling.cpp` compiles against its headers; llama-server itself was not built
here (RAM). **Gate 1 on the L4 is needed again before a live run.**

## llama.cpp's licence

MIT License

Copyright (c) 2023-2026 The ggml authors

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the
"Software"), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish,
distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to
the following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF
MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR
ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH
THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
