# The token channel against its design: a gap audit (2026-11-25)

Master plan items S2, S7, S8, S9, S11, D4, D5, D6 ([master plan](2026-11-25-math-master-plan.md)). Sources read: the
[design](2026-11-12-mip-token-channel-design.md) (all of it), the [detection coverage plan](2026-11-10-detection-coverage-plan.md)
(sections 4 and 6), `tools/igc/mip_channel.py`, `tools/igc/mip_planner.py`, `tools/igc/tir4b.py` (`Ids`, `Rollout`, `drive_http`,
`run`), `tools/igc/unified_detect.py`, `tools/igc/loop_class.py`, `third_party/llama.cpp/mip-channel.patch` (its wire format), and the
stored answers of `results/token-channel/` (dev1, dev2, miss1; arms a = text puts, b = the channel; 144 answers; **4B NVFP4 W4A8 ·
llama.cpp(+MIP) · PC layer**; development rows). Every count below is from those answers and is reproduced by the script named with it.

The question the developer asked: does value insertion cover the design? **Short answer: at `=` and `\approx`, yes, with one small
registration gap; everywhere else the design names (a line end, mid-line, an operator, `\equiv`, a value word, a wrong digit being
chosen), no, in round 10's arm CH.** And detection did not move to the stream: until this audit's build, the loop detectors read text
by chunk in the driver, and nothing measured each detector inside its own condition.

## 1. Where the channel can act: the triggers

The shim asks MIP only after a trigger token (and once at a request's first sample). The trigger set is computed in `tir4b.run()`:
`ids.equals | ids.approx | (ids.relations if --relation-put)`, from `tir4b.Ids`:

| Trigger set | Tokens (Qwen3.5 vocabulary) | Asked in round 10 CH |
|---|---|---|
| `ids.equals` | `=`, ` =` (2 tokens: a token whose text, stripped, is `=`) | yes |
| `ids.approx` | `approx` (the 4B writes `\approx` as ` \` + `approx`), `≈`, ` ≈` | yes (`--approx-put`) |
| `ids.relations` | `is`, ` is`, `\tis`, ` makes`, `makes`, ` gives`, `equals`, ` equals`, ` becomes`, ` yields`, `equiv`, ` equiv` | **no**: only under `--relation-put`, not in CH |
| line ends (`ids.lines`: 198, 271) | | **no**: not a trigger in any arm |

What the thinking writes, and where an ask happens (`scripts/pc/trigger_census.py`, `results/token-channel/trigger-census.txt`; the
model's own tokens of the thinking, software's spans skipped; the planner run with CH's put flags):

| Place in the thinking | Text arms (a) | Channel arms (b) | Asked | What is missing |
|---|---|---|---|---|
| `=` / ` =` | 25,466 (a plan at 14,388) | 24,553 (a plan at 11,013) | yes | nothing: the `=` reader's own refusals decide |
| `\approx`, `≈` | 1,120 (702) | 732 (237) | yes | nothing |
| a token that ends in `=` with more before it: `)=`, `}=`, `` `= ``, `|=` | 161 | 366 | **no** | a registration: 527 places, **18** where the reader computes a value (`)=` 14, `|=` 4). Built: `--glued-equals` |
| a token where the value begins inside it: `=-`, `=\`, `=(` (and `=i`, `=x`, ... in subscripts) | 435 | 462 | **no** | a plan that starts mid-token; on these answers the `=` reader reads **0** of the 465 `=-`, `=\`, `=(` places (they are `x=-5`, `a_1=-3`: not arithmetic), so nothing is lost today |
| `\equiv`, value words (`is`, `equals`, `gives`, ...) | 11,053 | 9,793 | under `--relation-put` only | on in no measured arm since round 10; the design's census: a value is stated at about a third of the word places (2.4 % of relation places) |
| arrows (`→`, `\to`, `\Rightarrow`) | 341 | 93 | no | by decision: an arrow is no equality (design, "Phases 2-4") |
| an operator mid-line (`\times`, `×`, `+`, `-`, `/`, `\cdot`, `\div`) | 73,208 | 62,918 | no | **a new reader**: no rule says what to steer at an operator; the call point is built (`TokenReader`, section 4) |
| a line end | 57,388 | 48,089 | no | **a new reader** to steer at a line start (D8's closed equation, I2's repeating decimal, S6's tracker); a line end is now read by the stream detectors without an ask (section 4); a plan there still needs an ask, and none is registered |

So the design's table "where it can act: any position: mid-line, `\equiv`, the 621 points D2 leaves unput" is met at `=` and `\approx`
only. The rest needs either a trigger (a registration, cheap) or a reader that says what value is true at that place (not cheap, and
each from its case's statement). The trigger alone does nothing without a reader.

## 2. Every mechanism and detector: promised, built, exercised, gap

"CH" = round 10's arm CH flags: `--inline-calc --mathbackend --inline-plain --inline-style general --no-digit-join --guard-progress
--loop-close --answer-close --early-cycle --shape-cap 1024 --cover-cap 32768 --think-only --question-quote --approx-put --answer-rewind 2
--letter-count --question-line --long-value --channel`.

### Values put or steered

| Mechanism | The design promised on the channel | The code today | In CH | Gap |
|---|---|---|---|---|
| `=` value (`--inline-calc --mathbackend --inline-plain --inline-style general`) | force or bias the value's tokens after `=`; at any position | `mip_planner.Planner.on_trigger` -> `Rollout.put_value` (the text arm's rules, gate 2: 29,645 of 29,645 the same) at `ids.equals` | yes | force only (no bias, S4); glued `=` not asked (section 1, now `--glued-equals`); a value begun inside a token not plannable (0 readable today) |
| `--long-value` | (its own kind) | the same path, kind `long value` | yes | none |
| `--no-digit-join` | a bias per token | the plan's `after_ban` (banned for one step after the value) | yes | none in function; counted per plan, not per answer |
| `--approx-put` | force the 10 digits | `Planner.on_trigger` -> `Rollout.approx_put_value` at `ids.approx` | yes | none |
| `--question-line` (the fixed computation) | a steered line at the start | `Planner.at_start` at the first request's seq 0 | yes | a rational value only (no surd line; design, phase 1 results) |
| `--letter-count` | steered counts, not a hint | `Planner.at_start` | yes | none |
| `--question-quote` | steer the quote's tokens | detection in the driver: `Rollout.copy_cut` reads finished lines **at a request's end** (every 1,024 tokens), drops the text after the copy, queues the quote (`steer_queue`), steered at the next request's seq 0 (`Planner.pending`); at a loop: `quote_at_loop` + `close_after_quote` | yes | the copy is found up to a chunk late and the tokens after it are thrown away; on the stream it would be a line-end reader (call point built, the reader not ported) |
| `--think-only` | no steering in the answer | `Planner.on_trigger` returns nothing outside the thinking | yes | none |
| wrong-value suppression (phase 3: "a wrong digit's token lowered as it is chosen") | at every place MIP knows the value | only the soft plans: a ban of a number's start at `\equiv` / value words (`--relation-put`) and at an echo-guarded `=` (`--suppress-wrong`) | **no** | off in CH; and inside a value nothing is "lowered", the DAG forces |
| `--relation-put`, `--suppress-wrong` | phase 2-3 | built (`relation_put.py`, planner) | no | the simulation says a frozen run cannot reach p < 0.05 (design, "Before a frozen run") |
| `--factor-fact` (LD) | the gcd as a local fact through the queue | `Rollout.factor_check` at a request's end, queued | no | as `--question-quote`: found a chunk late |
| first experiment: force against `--logit-value` +8 | phase 1 | not run; `--logit-value` is refused with `--server` | no | open (S4) |
| the plan types: nothing, a bias map, force, end the request | goal 1 | `{"dag", "after_ban", "soft"}` only (`mip-channel.patch`) | n/a | no bias map, no "end the request" plan, no probabilities with an ask (S1); another agent is extending the wire |
| "add the right token if the filters removed it" | goal 1 | the shim is at the head of the chain and sets every other token to -inf | yes | none |
| steer only when needed | S3 | every readable value is planned | yes | needs S1 (the rank probe: rank 1 at 92.3 % of 300 puts) |

### Detectors and closers

| Detector / closer | Promised | The code today | In CH | Gap |
|---|---|---|---|---|
| `--early-cycle` | read the stream | `Rollout.early_cut`: after a request ends, every line end of its tokens; the tail past a hit dropped | yes | after the fact (up to 1,024 tokens late, then thrown away); **skipped** for a chunk on which `copy_cut`, `factor_check` or `close_after_quote` acted first (their `return` comes before it in `take`) |
| the repeat check (`external_score.repeating`: exact cycle, digit-masked count, `line_back`) | read the stream | `Rollout.looping_now` at a request's end (`CHUNK` 1,024) | yes | `line_back` runs only when the window ends on a line token or its length is a multiple of 4,096; under the channel a request ends at 1,024 tokens, not at a line, so **`line_back` effectively runs every 4,096 tokens**: both closes it made in dev1's channel arm came at 8,192 and 12,288 tokens, 966 and 1,950 tokens after the line was written the 16th time |
| `--guard-progress` | (modifies the count) | inside `counting` | yes | its let-go was not counted (now counted, D5) |
| `--shape-cap`, `--cover-cap` | read the stream | `Rollout.looping_now` at a request's end | yes | not ported to the stream (kept in the driver) |
| `--loop-close` | force `</think>` | the driver puts `\n</think>\n\n` as text after the request ends (`Rollout.on_loop`) | yes | the close is a text put, not a forced token; a close with no cut could be a forced plan (not built) |
| `--answer-close` | force the cue's tokens | `Rollout.close_answer`: cut, then the cue as text | yes | as the design says ("the cut"), the cut needs a request |
| `--answer-rewind 2` | all of it on the request path | `Rollout.rewind_answer` | yes | none (as designed) |
| the rule for two mechanisms on one step (S9) | phase 4 | none | — | the driver's close at a request's end can land where a value plan has begun (the plan is dropped at the next request). In the stored channel answers: **1** case of 11,084 plans (`miss1 div_big-1395#1`: a plan begun on the request's last token, the close put there; nothing of the value written). Built now for the stream's actions (section 4); the driver's own close still acts without it |
| hand-value check `--check-hand` | (coverage plan) | `Rollout.check_line` at line stops | no | off with its measured reason (12 of 64 flags false) |
| question reader `--question-value` | slot 1 | `--question-line` replaces it under the channel | no (`--question-line` yes) | the coverage plan's slot is filled by `--question-line`; `--question-value` itself stays off |
| loop kind classifier | per-kind handling | `loop_class.py`, offline | no | not live |
| `UnifiedDetector` | measured | wired nowhere until this build | no | its latent stages need router / next / text_lr (the probe_L24 / probe_L31 inputs are dropped 2026-11-25): no engine in use exposes them; only its stage-3 exact gate is measurable (now `--unified-detect`) |
| ThinkBrake reading, readiness, router, drafter, engine parser, sidecar | (coverage plan) | engine-side or not built | no | need S1 or an engine that exposes the signal |
| per-detector counts in a run | coverage plan section 4 | none in the report | — | built now (D5) |

### The coverage plan's queue (section 6)

The cause split of the `=` reader's 621 unput points (D4) is not done; the census above is not that split (it counts places, not the
reader's refusals). The union matrix is not built. Neither is touched by this build.

## 3. The gaps, in order of how much of the design they leave uncovered

1. **Detection is not on the stream.** The design's detectors "read the stream, no action of their own"; in the code they read text by
   chunk in the driver, act up to 1,024 tokens late, and the line-repeat check runs every 4,096 tokens under the channel. Built now:
   the stream detectors (section 4), proven equal to the driver's functions; acting on them (`--stream-act`) is built and tested with the
   fake shim, not run live.
2. **Mid-line and line-start positions have no reader.** 136,126 operator places and 105,477 line ends in the thinking; no rule says
   what is true there. The design's "any position" needs D8 (a closed equation), S6 (an algorithm tracker), I2 (a repeating decimal):
   other agents' readers. The call points are built (`LineReader`, `TokenReader`).
3. **The plan has no softer kind and no "end the request".** Force or ban only; the design's bias (S4), the probabilities (S1) and the
   end-of-request plan are not in the wire format.
4. **`\equiv` and value words are off in CH.** 20,846 relation-word places (a value at about a third of them, by the design's hand
   read) are asked only under `--relation-put`, which the simulation says cannot be measured at p < 0.05 on the rows available.
5. **No conflict rule existed.** Built now for the stream's actions; the driver's own close still acts without it (1 case in the
   stored channel answers, harmless).
6. **No per-detector counts.** Built now (D5).
7. **Glued `=` tokens.** 527 places, 18 values: built (`--glued-equals`, a registration). A value begun inside a token: 0 readable here.

## 4. What this audit's build adds (all additive, all off unless named)

- `tools/igc/stream_detect.py` (S2): `Stream` fed every token (a request's prompt as context, each sampled token as new);
  `EarlyCycle`, `RepeatCycle`, `LineBack` (the driver's `early_cycle`, `repeating`'s exact cycle and counting, `line_back` as a running
  count); `UnifiedWatch` (D6, read-only); `LineReader` / `TokenReader`, the call points for other readers. In the service:
  `ChannelService.enable_streams`, `take_action`, `stream_stats`; flags `--stream-detect` (counted only), `--stream-act` (the driver
  applies the action: `Rollout.take_stream_action` cuts back to the finding and calls `on_loop`, or a step back queues its plan),
  `--unified-detect`.
- **S9, the conflict rule** (`stream_detect.Arbiter`, one place): a read-only detector never acts; several findings at one step make
  one action (by `ORDER`), the rest merged; one action waiting at a time; a value being steered or a queued plan defers the action to
  the plan's end (a close or a cut never lands inside a value); a soft plan not begun yields; no plan, the action goes on. Tests:
  `tools/test_stream_detect.py`, `ConflictRule` and `ServiceStreams.test_a_steered_value_defers_the_close`.
- **D5** (`tools/igc/detect_report.py`): `report.json` gains `detectors`: every mechanism of the arm, `on` or `off: <reason>`, with read
  / held / acted / declined-by-reason from the answers (`Rollout.count`, kept in each record's `detect`) and the channel's events.
- `--glued-equals` (a registration): `tir4b.glued_equals`.

**Replay parity** (`scripts/pc/stream_parity.py`, `results/token-channel/stream-parity.txt`): 144 answers, 2,527,896 tokens. At every line end the model
wrote in the thinking (105,477), `tir4b.early_cycle` and the stream's `EarlyCycle` agree on all (the driver's function finds 64): **0
differences**. At every point the stream reads the repeat check (225,819 in the thinking, 41,676 in the answer), the driver's whole
`repeating(window, guard_progress)` against `RepeatCycle` or `LineBack`: **0 differences**. Against what the driver did: all 64 closes
made by `--early-cycle` are found by the stream at the line end just before the close; of the 18 thinking closes made by another check,
the stream finds 12 first (38,915 tokens sooner in all; the other 6 were `--shape-cap` / `--cover-cap`, not ported); of 50 answer
closes, 45 cut their loop out of the stored text, so the stored text cannot show where it was. To read before `--stream-act` runs live:
the stream reads the repeat check at every line end, the driver only at a request's end, and the check is not monotone; in
`miss1/a dm_div_big-5070#1` the stream finds a repeat cycle at token 15,041 and the driver closed at 43,694. Whether such an earlier
finding is the same loop or a short repeat the model left by itself is not read yet.

**Behaviour with the existing flags:** the Planner at every `=` / `\approx` of the 144 answers (51,871 asks, 26,340 plans)
and `looping_now` at every 1,024th token (2,026 checks) give byte-identical output before and after this build
(`results/token-channel/plan-parity.txt`); tools tests 1,088 before, 1,124 after, the same 1 failure and 12 errors (missing modules).

## ภาษาไทย

# token channel เทียบกับแบบที่ออกไว้: ตรวจช่องว่าง (2026-11-25)

รายการในแผนแม่บท S2, S7, S8, S9, S11, D4, D5, D6 แหล่งที่อ่าน: [design](2026-11-12-mip-token-channel-design.md) ทั้งฉบับ,
[แผน coverage ของการตรวจจับ](2026-11-10-detection-coverage-plan.md) หัวข้อ 4 และ 6, โค้ด `mip_channel.py`, `mip_planner.py`, `tir4b.py`
(`Ids`, `Rollout`, `drive_http`, `run`), `unified_detect.py`, `loop_class.py`, รูปแบบข้อความใน `mip-channel.patch` และคำตอบที่เก็บไว้ใน
`results/token-channel/` (dev1, dev2, miss1; arm a = ใส่ค่าเป็นข้อความ, b = ผ่าน channel; 144 คำตอบ; **4B NVFP4 W4A8 · llama.cpp(+MIP) ·
PC layer**; แถวชุดพัฒนา) ทุกจำนวนข้างล่างมาจากคำตอบชุดนี้ และทำซ้ำได้ด้วย script ที่ระบุไว้

คำถามของผู้พัฒนา: การใส่ค่าครอบคลุมตามแบบหรือยัง **คำตอบสั้น: ที่ `=` และ `\approx` ครอบคลุม มีช่องว่างเล็ก ๆ ด้านการลงทะเบียน token
หนึ่งจุด ส่วนตำแหน่งอื่นที่แบบระบุไว้ (จบบรรทัด กลางบรรทัด ตัวดำเนินการ `\equiv` คำบอกค่า ตัวเลขผิดขณะถูกเลือก) ยังไม่ครอบคลุม
ใน arm CH ของรอบ 10** และการตรวจจับยังไม่ได้ย้ายไปอยู่บน stream: ก่อนงานนี้ ตัวตรวจ loop อ่านข้อความทีละก้อนใน driver และยังไม่มีอะไร
วัดตัวตรวจแต่ละตัวภายในเงื่อนไขของมันเอง

## 1. channel ทำงานได้ที่ไหน: token กระตุ้น

shim ถาม MIP เฉพาะหลัง token กระตุ้น (และครั้งเดียวตอนเริ่ม request) ชุด token กระตุ้นคำนวณใน `tir4b.run()`:
`ids.equals | ids.approx | (ids.relations ถ้ามี --relation-put)`

| ชุด | token (คำศัพท์ของ Qwen3.5) | ถามใน CH รอบ 10 |
|---|---|---|
| `ids.equals` | `=`, ` =` (2 token) | ถาม |
| `ids.approx` | `approx` (4B เขียน `\approx` เป็น ` \` + `approx`), `≈`, ` ≈` | ถาม (`--approx-put`) |
| `ids.relations` | `is`, ` is`, ` makes`, ` gives`, `equals`, ` becomes`, ` yields`, `equiv` ฯลฯ | **ไม่ถาม**: เฉพาะเมื่อมี `--relation-put` ซึ่งไม่อยู่ใน CH |
| จบบรรทัด (198, 271) | | **ไม่ถาม** ในทุก arm |

สิ่งที่ส่วนคิดเขียน และจุดที่มีการถาม (`scripts/pc/trigger_census.py`, `results/token-channel/trigger-census.txt`; นับเฉพาะ token ที่
model เขียนเองในส่วนคิด ข้าม span ของ software; planner ใช้ flag ใส่ค่าของ CH):

| ตำแหน่งในส่วนคิด | arm ข้อความ (a) | arm channel (b) | ถาม | สิ่งที่ขาด |
|---|---|---|---|---|
| `=` / ` =` | 25,466 (มี plan 14,388) | 24,553 (มี plan 11,013) | ถาม | ไม่ขาด: การปฏิเสธของตัวอ่าน `=` เป็นตัวตัดสิน |
| `\approx`, `≈` | 1,120 (702) | 732 (237) | ถาม | ไม่ขาด |
| token ที่ลงท้ายด้วย `=` และมีอักษรอื่นนำหน้า: `)=`, `}=`, `` `= ``, `|=` | 161 | 366 | **ไม่ถาม** | แค่ลงทะเบียน: 527 จุด ตัวอ่านคำนวณค่าได้ **18** จุด (`)=` 14, `|=` 4) สร้างแล้ว: `--glued-equals` |
| token ที่ค่าเริ่มอยู่ข้างใน: `=-`, `=\`, `=(` (และ `=i`, `=x` ใน subscript) | 435 | 462 | **ไม่ถาม** | ต้องมี plan ที่เริ่มกลาง token; ในคำตอบชุดนี้ตัวอ่าน `=` อ่านได้ **0** จาก 465 จุดของ `=-`, `=\`, `=(` (เป็น `x=-5`, `a_1=-3` ไม่ใช่เลขคณิต) จึงยังไม่เสียอะไร |
| `\equiv` และคำบอกค่า (`is`, `equals`, `gives` ฯลฯ) | 11,053 | 9,793 | เฉพาะ `--relation-put` | ไม่ได้เปิดใน arm ใดที่วัดตั้งแต่รอบ 10; census ของ design: ประมาณหนึ่งในสามของจุดคำเป็นการบอกค่าจริง |
| ลูกศร | 341 | 93 | ไม่ถาม | ตัดสินใจไว้แล้ว: ลูกศรไม่ใช่การเท่ากัน |
| ตัวดำเนินการกลางบรรทัด (`\times`, `×`, `+`, `-`, `/`, `\cdot`, `\div`) | 73,208 | 62,918 | ไม่ถาม | **ต้องมีตัวอ่านใหม่**: ยังไม่มีกฎว่าจะ steer อะไรที่ตัวดำเนินการ; จุดเรียกสร้างแล้ว (`TokenReader`) |
| จบบรรทัด | 57,388 | 48,089 | ไม่ถาม | **ต้องมีตัวอ่านใหม่** เพื่อ steer ที่ต้นบรรทัด (สมการปิดของ D8, ทศนิยมซ้ำของ I2, ตัวตามอัลกอริทึมของ S6); ตอนนี้ตัวตรวจบน stream อ่านจบบรรทัดได้โดยไม่ต้องถาม แต่การวาง plan ที่นั่นยังต้องถาม และยังไม่ได้ลงทะเบียน |

สรุป: ตารางของ design ที่เขียนว่า "ทำงานได้ทุกตำแหน่ง: กลางบรรทัด, `\equiv`, 621 จุดที่ D2 ไม่ได้ใส่ค่า" ทำได้จริงเฉพาะที่ `=` และ
`\approx` ที่เหลือต้องมี token กระตุ้น (แค่ลงทะเบียน ถูก) หรือตัวอ่านที่บอกได้ว่าค่าใดจริงที่ตำแหน่งนั้น (ไม่ถูก และต้องสร้างจากข้อความของ
กรณีทีละกรณี) token กระตุ้นอย่างเดียวไม่ทำอะไรถ้าไม่มีตัวอ่าน

## 2. ทุกกลไกและตัวตรวจ: สัญญาไว้ สร้างแล้ว ถูกใช้ใน CH หรือไม่ และช่องว่าง

"CH" คือ flag ของ arm CH รอบ 10 (รายการเต็มในฉบับภาษาอังกฤษข้างบน)

### ค่าที่ใส่หรือ steer

| กลไก | design สัญญาไว้บน channel | โค้ดวันนี้ | ใน CH | ช่องว่าง |
|---|---|---|---|---|
| ค่าหลัง `=` | บังคับหรือ bias token ของค่า ทุกตำแหน่ง | `Planner.on_trigger` -> `Rollout.put_value` (gate 2: ตรงกัน 29,645 จาก 29,645) ที่ `ids.equals` | ใช้ | บังคับอย่างเดียว ไม่มี bias (S4); `=` ที่ติดกับอักษรอื่นไม่ถูกถาม (ตอนนี้มี `--glued-equals`); ค่าที่เริ่มกลาง token วาง plan ไม่ได้ (วันนี้อ่านได้ 0) |
| `--long-value` | ชนิดของตัวเอง | ทางเดียวกัน ชนิด `long value` | ใช้ | ไม่มี |
| `--no-digit-join` | bias ทีละ token | `after_ban` ของ plan | ใช้ | ไม่มีในแง่การทำงาน; นับต่อ plan ไม่ใช่ต่อคำตอบ |
| `--approx-put` | บังคับ 10 หลัก | `Rollout.approx_put_value` ที่ `ids.approx` | ใช้ | ไม่มี |
| `--question-line` | steer บรรทัดตอนเริ่ม | `Planner.at_start` | ใช้ | เฉพาะค่าตรรกยะ |
| `--letter-count` | steer จำนวนตัวอักษร | `Planner.at_start` | ใช้ | ไม่มี |
| `--question-quote` | steer คำของโจทย์ | ตรวจใน driver: `copy_cut` อ่านบรรทัดที่จบแล้ว **ตอน request จบ** (ทุก 1,024 token) ทิ้งข้อความหลังบรรทัดที่คัดลอกผิด แล้วเข้าคิว steer ที่ request ถัดไป | ใช้ | เจอช้าได้ถึงหนึ่งก้อน และทิ้ง token หลังจุดนั้น; บน stream ควรเป็นตัวอ่านที่จบบรรทัด (จุดเรียกสร้างแล้ว ยังไม่ได้ย้ายตัวอ่าน) |
| `--think-only` | ไม่ steer ในคำตอบ | planner ไม่คืนอะไรนอกส่วนคิด | ใช้ | ไม่มี |
| กดค่าที่ผิด (ระยะ 3) | ทุกจุดที่ MIP รู้ค่า | เฉพาะ soft plan ที่ `\equiv` / คำบอกค่า และ `=` ที่ echo guard ปล่อย | **ไม่ใช้** | ปิดใน CH; ภายในค่าไม่มีการ "กด" มีแต่บังคับ |
| `--relation-put`, `--suppress-wrong` | ระยะ 2-3 | สร้างแล้ว | ไม่ใช้ | simulation บอกว่าชุด frozen วัดไม่ถึง p < 0.05 |
| `--factor-fact` | gcd เป็นข้อเท็จจริง | `factor_check` ตอน request จบ แล้วเข้าคิว | ไม่ใช้ | เจอช้าหนึ่งก้อนเหมือน quote |
| การทดลองแรก: บังคับเทียบ `--logit-value` +8 | ระยะ 1 | ยังไม่รัน; `--logit-value` ใช้กับ `--server` ไม่ได้ | ไม่ใช้ | เปิด (S4) |
| ชนิดของ plan: ไม่ทำ, bias, บังคับ, จบ request | เป้าหมาย 1 | มีแค่ `dag`, `after_ban`, `soft` | n/a | ไม่มี bias map, ไม่มี plan "จบ request", ไม่มีความน่าจะเป็นมากับคำถาม (S1); agent อื่นกำลังขยาย |
| "เพิ่ม token ที่ถูกถ้าตัวกรองตัดทิ้ง" | เป้าหมาย 1 | shim อยู่หัวสาย ตั้ง token อื่นเป็น -inf | ใช้ | ไม่มี |
| steer เฉพาะเมื่อจำเป็น | S3 | วาง plan ทุกค่าที่อ่านได้ | ใช้ | ต้องมี S1 |

### ตัวตรวจและตัวปิด

| ตัวตรวจ / ตัวปิด | สัญญาไว้ | โค้ดวันนี้ | ใน CH | ช่องว่าง |
|---|---|---|---|---|
| `--early-cycle` | อ่าน stream | `early_cut`: หลัง request จบ อ่านทุกจบบรรทัดของก้อนนั้น ทิ้งส่วนเกินหลังจุดที่เจอ | ใช้ | เจอทีหลัง (ช้าได้ถึง 1,024 token แล้วทิ้ง); **ข้าม** ก้อนที่ `copy_cut`, `factor_check` หรือ `close_after_quote` ทำงานก่อน |
| การตรวจซ้ำ (`repeating`: cycle ตรงตัว, นับแบบปิดตัวเลข, `line_back`) | อ่าน stream | `looping_now` ตอน request จบ (1,024) | ใช้ | `line_back` ทำงานเฉพาะเมื่อหน้าต่างจบที่ token ขึ้นบรรทัดหรือยาวเป็นพหุคูณของ 4,096; บน channel request จบที่ 1,024 token ไม่ใช่ที่จบบรรทัด จึง **ทำงานจริงทุก 4,096 token**: การปิดสองครั้งของมันใน arm channel ของ dev1 เกิดที่ 8,192 และ 12,288 token หลังบรรทัดถูกเขียนครั้งที่ 16 ไปแล้ว 966 และ 1,950 token |
| `--guard-progress` | ปรับการนับ | ใน `counting` | ใช้ | ไม่เคยนับว่าปล่อยไปกี่ครั้ง (ตอนนี้นับแล้ว) |
| `--shape-cap`, `--cover-cap` | อ่าน stream | `looping_now` | ใช้ | ยังไม่ย้ายไป stream |
| `--loop-close` | บังคับ `</think>` | driver ใส่ `\n</think>\n\n` เป็นข้อความหลัง request จบ | ใช้ | เป็นการใส่ข้อความ ไม่ใช่บังคับ token |
| `--answer-close` | บังคับคำนำคำตอบ | ตัดแล้วใส่คำนำเป็นข้อความ | ใช้ | การตัดต้องใช้ request ตามแบบ |
| `--answer-rewind 2` | ทั้งหมดบนทาง request | `rewind_answer` | ใช้ | ไม่มี |
| กฎเมื่อสองกลไกต้องการขั้นเดียวกัน (S9) | ระยะ 4 | ไม่มี | — | การปิดของ driver ตอน request จบอาจลงตรงที่ plan ของค่าเพิ่งเริ่ม ในคำตอบ channel ที่เก็บไว้เกิด **1** ครั้งจาก 11,084 plan (`miss1 div_big-1395#1`: plan เริ่มที่ token สุดท้ายของ request แล้วการปิดลงตรงนั้น ยังไม่มีค่าใดถูกเขียน) ตอนนี้สร้างกฎแล้วสำหรับการกระทำของ stream; การปิดของ driver เองยังไม่ผ่านกฎ |
| `--check-hand` | (แผน coverage) | `check_line` | ไม่ใช้ | ปิดพร้อมเหตุผลที่วัดไว้ (12 จาก 64 ธงผิด) |
| ตัวอ่านโจทย์ `--question-value` | ช่องที่ 1 | ใต้ channel ใช้ `--question-line` แทน | ไม่ใช้ (`--question-line` ใช้) | ช่องนี้ถูกเติมด้วย `--question-line` |
| ตัวจำแนกชนิด loop | จัดการตามชนิด | `loop_class.py` offline | ไม่ใช้ | ยังไม่ live |
| `UnifiedDetector` | วัดผล | ไม่ได้ต่อที่ไหนเลยจนงานนี้ | ไม่ใช้ | ขั้นแฝงต้องใช้สัญญาณ (router, next, text_lr; probe_L24 / probe_L31 ยกเลิกแล้ว 2026-11-25) ที่ engine ที่ใช้อยู่ไม่เปิดให้; วัดได้แค่ขั้น 3 (ตอนนี้ `--unified-detect`) |
| ThinkBrake, readiness, router, drafter, parser ของ engine, sidecar | (แผน coverage) | ฝั่ง engine หรือยังไม่สร้าง | ไม่ใช้ | ต้องมี S1 หรือ engine ที่เปิดสัญญาณ |
| จำนวนต่อตัวตรวจในแต่ละรอบ | แผน coverage หัวข้อ 4 | ไม่มีในรายงาน | — | สร้างแล้ว (D5) |

### คิวของแผน coverage (หัวข้อ 6)

การแยกสาเหตุของ 621 จุดที่ตัวอ่าน `=` ไม่ใส่ค่า (D4) ยังไม่ได้ทำ census ข้างบนไม่ใช่การแยกนั้น (นับตำแหน่ง ไม่ใช่การปฏิเสธของตัวอ่าน)
ตาราง union ก็ยังไม่ได้สร้าง งานนี้ไม่ได้แตะทั้งสองอย่าง

## 3. ช่องว่าง เรียงตามขนาดของส่วนที่แบบยังไม่ครอบคลุม

1. **การตรวจจับยังไม่อยู่บน stream** ตัวตรวจอ่านข้อความทีละก้อนใน driver ทำงานช้าได้ถึง 1,024 token และตัวตรวจบรรทัดซ้ำทำงานทุก 4,096 token
   บน channel ตอนนี้สร้างตัวตรวจบน stream แล้ว พิสูจน์ว่าตรงกับฟังก์ชันของ driver; การลงมือจากผลของมัน (`--stream-act`) สร้างและทดสอบกับ
   shim ปลอมแล้ว ยังไม่ได้รัน live
2. **ตำแหน่งกลางบรรทัดและต้นบรรทัดไม่มีตัวอ่าน** ตัวดำเนินการ 136,126 จุดและจบบรรทัด 105,477 จุดในส่วนคิด ยังไม่มีกฎว่าอะไรจริงที่นั่น ต้องรอ
   D8, S6, I2 จาก agent อื่น จุดเรียกสร้างแล้ว (`LineReader`, `TokenReader`)
3. **plan ไม่มีแบบอ่อนกว่าและไม่มี "จบ request"** มีแค่บังคับหรือห้าม ยังไม่มี bias (S4) ความน่าจะเป็น (S1) และ plan จบ request
4. **`\equiv` และคำบอกค่าปิดอยู่ใน CH** 20,846 จุด ถามเฉพาะเมื่อมี `--relation-put`
5. **ไม่เคยมีกฎเมื่อสองกลไกขัดกัน** ตอนนี้มีสำหรับการกระทำของ stream; การปิดของ driver เองยังไม่ผ่านกฎ (1 ครั้งในคำตอบที่เก็บไว้ ไม่มีผลเสีย)
6. **ไม่มีจำนวนต่อตัวตรวจ** สร้างแล้ว (D5)
7. **token `=` ที่ติดกับอักษรอื่น** 527 จุด ได้ค่า 18 จุด สร้างแล้ว (`--glued-equals`) ค่าที่เริ่มกลาง token: อ่านได้ 0 ในชุดนี้

## 4. สิ่งที่งานนี้เพิ่ม (เพิ่มอย่างเดียว ปิดไว้ทั้งหมดถ้าไม่ระบุ flag)

- `tools/igc/stream_detect.py` (S2): `Stream` รับทุก token (prompt ของ request เป็นบริบท token ที่ sample เป็นของใหม่); `EarlyCycle`,
  `RepeatCycle`, `LineBack` (ฟังก์ชันเดียวกับ driver; `line_back` นับสะสม); `UnifiedWatch` (D6 อ่านอย่างเดียว); `LineReader` /
  `TokenReader` จุดเรียกสำหรับตัวอ่านอื่น ใน service: `enable_streams`, `take_action`, `stream_stats`; flag `--stream-detect` (นับอย่างเดียว),
  `--stream-act` (driver ลงมือ: `Rollout.take_stream_action` ตัดกลับไปที่จุดที่เจอแล้วเรียก `on_loop` หรือถอยแล้วเข้าคิว plan),
  `--unified-detect`
- **S9 กฎเมื่อขัดกัน** (`stream_detect.Arbiter` ที่เดียว): ตัวตรวจอ่านอย่างเดียวไม่ลงมือ; หลายผลในขั้นเดียวได้การกระทำเดียว (ตาม `ORDER`)
  ที่เหลือถูกรวม; รอได้ทีละการกระทำ; ค่าที่กำลัง steer หรือ plan ในคิวทำให้การกระทำเลื่อนไปที่ปลาย plan (ไม่ปิดหรือตัดกลางค่า); soft plan ที่
  ยังไม่เริ่มยอมให้; ไม่มี plan ก็ลงมือ มี test ทุกกรณี
- **D5** (`tools/igc/detect_report.py`): `report.json` มี `detectors` ทุกกลไกของ arm เป็น `on` หรือ `off: <เหตุผล>` พร้อม read / held /
  acted / declined ตามเหตุผล
- `--glued-equals` (แค่ลงทะเบียน token)

**Replay parity:** 144 คำตอบ 2,527,896 token ที่ทุกจบบรรทัดในส่วนคิด (105,477 จุด) `early_cycle` ของ driver
กับ `EarlyCycle` ของ stream ตรงกันทุกจุด (driver เจอ 64): **ต่าง 0** ที่ทุกจุดที่ stream อ่านการตรวจซ้ำ (ส่วนคิด 225,819 คำตอบ 41,676)
`repeating` ทั้งฟังก์ชันของ driver เทียบกับ `RepeatCycle` หรือ `LineBack`: **ต่าง 0** เทียบกับสิ่งที่ driver ทำ: การปิด 64 ครั้งของ
`--early-cycle` stream เจอที่จบบรรทัดก่อนการปิดพอดีทุกครั้ง; การปิดส่วนคิดด้วยตัวตรวจอื่น 18 ครั้ง stream เจอก่อน 12 ครั้ง (เร็วกว่ารวม 38,915
token; อีก 6 เป็น `--shape-cap` / `--cover-cap` ที่ยังไม่ย้าย); การปิดคำตอบ 50 ครั้ง ตัด loop ออกจากข้อความที่เก็บไว้ 45 ครั้ง จึงดูตำแหน่งไม่ได้
ต้องอ่านก่อนรัน `--stream-act` จริง: stream อ่านการตรวจซ้ำทุกจบบรรทัด driver อ่านเฉพาะตอน request จบ และผลไม่เป็นทางเดียว ใน
`miss1/a dm_div_big-5070#1` stream เจอที่ token 15,041 ส่วน driver ปิดที่ 43,694 ยังไม่ได้อ่านว่าเป็น loop เดียวกันหรือการซ้ำสั้น ๆ ที่ model
ออกมาเองได้

**พฤติกรรมของ flag เดิม:** planner ที่ทุก `=` / `\approx` ของ 144 คำตอบ (ถาม 51,871 ครั้ง plan 26,340) และ `looping_now` ทุก 1,024 token
(2,026 ครั้ง) ให้ผลเหมือนกันทุก byte ก่อนและหลังงานนี้; test ของ tools ก่อน 1,088 หลัง 1,124 ล้มเหลว 1 และ error 12 เหมือนเดิม (ขาด module)
