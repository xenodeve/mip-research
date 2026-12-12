# Knowledge: what MIP's interventions did, what went wrong, and why

The developer, 2026-12-06: "ให้ทำการเขียนเป็น knowledge folder ขึ้นมาใน docs เลยโดยเก็บการแทรกแซงและปัญหาที่เจอไว้พร้อมเหตุผลทั้งหมด
จะได้ไม่พลาดแบบนี้อีก" (translated: "write a knowledge folder in docs that keeps the interventions and the problems met, with all the
reasons, so this mistake is not made again").

**The mistake that prompted it.** In the Python mini-sandbox (PY4) the box value was steered where the model states the program's
output, after it had already walked through the whole program on its own and reached a wrong value; the model went back to its own
value again and again (PY4 (a): 23 of 29 step backs ended wrong; PY4 (b) V1: 26 of 26 closed answers replied the pre-steer value).
MIP-Math had met the same thing weeks earlier in its own terms (a correction after the line, `--check-hand`; a value put
before a close, `--loop-value`) and had kept the design it built on: the value steered at its place as the model writes each `=`, before a wrong
value stands in the context (live, that put won with the closers and lost alone, so it has no live measurement of its own as a fix;
PB-01). The lesson was not carried across modules, though the developer's rule is to reuse a fix another module tested first (CM-00). This folder exists so that the next module starts from what
the earlier ones learned. The full entry is [problems.md](problems.md) PB-01.

[ภาษาไทย](#ภาษาไทย)

## How to use it

- **Read it before designing or measuring a mechanism in any module.** Start with [cross-module.md](cross-module.md): its checklist
  asks, for the mechanism in hand, which module met the same problem and what solved it there, and points to the entries.
- **State which entries apply.** A plan row, a brief and a nine-item report name the entries (`IV-...`, `PB-...`, `CM-...`) that bear
  on the mechanism, and say what the mechanism does differently where an entry records a failure (`AGENTS.md`, "Read the knowledge
  folder first").
- **Write to it in the same turn as the record.** A new intervention, a measured result or a problem met goes into the page here in
  the same turn as its record, plan row and catalog page. An id is never reused; a corrected entry keeps its id and says what changed.
- **It is a digest, not the source.** Every number here is copied from the catalog (`docs/INDEX.md` and its pages), the master plans
  or a record in `results/`, with its build label and a link; when they disagree the source wins and this page is fixed. Withdrawn
  claims appear only as pointers to [ERRATA](../ERRATA.md). The full rows stay in [failures.md](../failures.md) (P, L, D, I, C, S, T,
  M ids), which these pages cite rather than copy.

## The pages

| Page | What it holds | Entries |
|---|---|---|
| [interventions.md](interventions.md) | Every kind of act MIP has (all modules): what it does, where in the stream, its kind, the ruling that allows it, the best measured result with its build label and record, **why it worked or failed**, and what transfers | 43 (IV-M1..M18, IV-A1..A9, IV-P1..P11, IV-S1..S2, IV-T1..T2, IV-Y1; ids by module) |
| [problems.md](problems.md) | Problems met and their lessons: the case stated without a set's wording, the evidence, the cause, the fix or status, and how not to repeat it | 39 (PB-01..PB-39) |
| [cross-module.md](cross-module.md) | The checklist to run when designing a mechanism in a new module: which module met this problem, what solved it there | 17 (CM-00..CM-16; CM-00 is reuse first) |
| [references.md](references.md) ([ไทย](references.th.md)) | Other people's published work: where MIP stands in the field, the closest prior art per module, independent evidence for the problems recorded here, the cautions MIP's numbers must answer, and every paper with its relation and read level | 419 papers in 20 sections (412 with an arXiv id); 13 works not yet verified; two software or informal sources noted apart |

The id prefixes: IV-M MIP-Math, IV-A MIP-Antiloop, IV-P MIP-Sandbox (the Python mini-sandbox and the older sandbox), IV-S MIP-Search,
IV-T MIP-Tools / MCP Adapter, IV-Y MIP-Syntax.

## Build labels used on these pages

From [INDEX, "Model builds"](../INDEX.md#model-builds); every number on these pages carries one of them, never pooled:
**4B NVFP4 W4A8 · llama.cpp+MIP · PC layer** (the token channel's runs, bed 4, every module run), **4B NVFP4 W4A8 · llama.cpp · PC
layer** (round 9), **4B bf16 · vLLM · A100** (rounds 1-8, the loop rows), **4B NVFP4 W4A8 · llama.cpp+MIP · Colab L4** (frozen10),
**Flash-Next IQ2_XS · Strata-xeno** (the engine pipeline). Where a source gives a shorter label, the entry quotes it as the source
gives it and says so.

---

## ภาษาไทย

# Knowledge: การแทรกแซงของ MIP ทำอะไรได้ อะไรพลาด และเพราะอะไร

ผู้พัฒนา 2026-12-06: "ให้ทำการเขียนเป็น knowledge folder ขึ้นมาใน docs เลยโดยเก็บการแทรกแซงและปัญหาที่เจอไว้พร้อมเหตุผลทั้งหมด
จะได้ไม่พลาดแบบนี้อีก"

**ความผิดพลาดที่ทำให้ต้องมีโฟลเดอร์นี้** ใน Python mini-sandbox (PY4) ค่าจาก box ถูก steer ตรงที่ model บอก output ของโปรแกรม
แต่เป็นตอนที่ model ไล่โปรแกรมเองจนจบและได้ค่าผิดไปแล้ว model จึงกลับไปใช้ค่าของตัวเองซ้ำแล้วซ้ำอีก (PY4 (a): step back 23 จาก 29
ครั้งจบผิด; PY4 (b) V1: 26 จาก 26 คำตอบที่ปิด thinking แล้ว ตอบค่าเดิมก่อน steer) ฝั่ง MIP-Math เคยเจอเรื่องเดียวกันมาก่อนในรูปของมันเอง
(แก้ค่าหลังบรรทัดจบ `--check-hand`; ใส่ค่าก่อนปิด `--loop-value`) และเก็บแนวทางที่สร้างต่อไว้แล้ว คือ steer ค่าตรงตำแหน่งตอนที่ model กำลังเขียน
`=` แต่ละตัว ก่อนที่ค่าผิดจะค้างอยู่ใน context (แบบ live การใส่นี้ชนะเมื่อรวมกับ closer และแพ้เมื่อใช้ลำพัง จึงยังไม่มีการวัด live แยกของตัวเองว่าแก้ได้; PB-01)
บทเรียนนี้ไม่ได้ถูกส่งต่อข้าม module ทั้งที่กฎของผู้พัฒนาคือใช้วิธีแก้ที่ module อื่นทดสอบแล้วก่อน (CM-00) โฟลเดอร์นี้มีไว้ให้ module ถัดไปเริ่มจากสิ่งที่ module
ก่อนหน้าเรียนมาแล้ว รายละเอียดเต็มอยู่ที่ [problems.md](problems.md) PB-01

## วิธีใช้

- **อ่านก่อนออกแบบหรือวัดกลไกใน module ไหนก็ตาม** เริ่มที่ [cross-module.md](cross-module.md) checklist ในนั้นถามว่ากลไกที่กำลังทำ
  เคยมี module ไหนเจอปัญหาเดียวกัน และที่นั่นแก้ด้วยอะไร แล้วชี้ไปที่ entry
- **ระบุว่า entry ไหนเกี่ยวข้อง** แถวในแผน brief และรายงานเก้าข้อ ต้องบอก entry (`IV-...`, `PB-...`, `CM-...`) ที่เกี่ยวกับกลไกนั้น
  และถ้า entry บันทึกความล้มเหลวไว้ ต้องบอกว่ากลไกใหม่ทำต่างไปอย่างไร (`AGENTS.md` หัวข้อ "Read the knowledge folder first")
- **เขียนลงที่นี่ใน turn เดียวกับ record** การแทรกแซงใหม่ ผลที่วัดได้ หรือปัญหาที่เจอ ต้องลงหน้านี้ใน turn เดียวกับ record แถวในแผน
  และหน้า catalog ห้ามใช้ id ซ้ำ entry ที่แก้แล้วคง id เดิมและบอกว่าเปลี่ยนอะไร
- **เป็นบทสรุป ไม่ใช่ต้นทาง** ตัวเลขทุกตัวที่นี่คัดมาจาก catalog (`docs/INDEX.md` และหน้าย่อย) แผนแม่บท หรือ record ใน `results/`
  พร้อม build label และลิงก์ ถ้าขัดกัน ต้นทางถูก แล้วแก้หน้านี้ ข้อความที่ถอนแล้วมีเพียงลิงก์ไปที่ [ERRATA](../ERRATA.md) แถวเต็มยังอยู่ที่
  [failures.md](../failures.md) (id P, L, D, I, C, S, T, M) ซึ่งหน้านี้อ้างถึงแทนการคัดลอก

## หน้าต่าง ๆ

| หน้า | เก็บอะไร | จำนวน entry |
|---|---|---|
| [interventions.md](interventions.md) | การแทรกแซงทุกแบบที่ MIP มี (ทุก module): ทำอะไร อยู่ตรงไหนของ stream เป็นชนิดไหน คำตัดสินที่อนุญาต ผลที่ดีที่สุดพร้อม build label และ record **ทำไมได้ผลหรือไม่ได้ผล** และอะไรที่ใช้ต่อได้ | 43 (IV-M1..M18, IV-A1..A9, IV-P1..P11, IV-S1..S2, IV-T1..T2, IV-Y1; id แยกตาม module) |
| [problems.md](problems.md) | ปัญหาที่เจอและบทเรียน: กรณีที่เขียนโดยไม่อ้างถ้อยคำของชุด หลักฐาน สาเหตุ การแก้หรือสถานะ และวิธีไม่ให้ซ้ำ | 39 (PB-01..PB-39) |
| [cross-module.md](cross-module.md) | checklist ที่ต้องไล่ตอนออกแบบกลไกใน module ใหม่: module ไหนเจอปัญหานี้ และที่นั่นแก้ด้วยอะไร | 17 (CM-00..CM-16; CM-00 คือใช้ของเดิมก่อน) |
| [references.th.md](references.th.md) ([English](references.md)) | งานตีพิมพ์ของคนอื่น: MIP อยู่ตรงไหนในวงการ งานก่อนหน้าที่ใกล้ที่สุดของแต่ละ module หลักฐานจากภายนอกของปัญหาที่บันทึกไว้ที่นี่ สิ่งที่ตัวเลขของ MIP ต้องตอบ และ paper ทุกชิ้นพร้อมความสัมพันธ์และระดับการอ่าน | 419 paper ใน 20 หมวด (412 ตัวมี arXiv id); 13 งานที่ยังไม่ได้ตรวจ; software หรือแหล่งไม่เป็นทางการอีกสองแหล่งบันทึกแยกไว้ |

prefix ของ id: IV-M คือ MIP-Math, IV-A คือ MIP-Antiloop, IV-P คือ MIP-Sandbox (Python mini-sandbox และ sandbox รุ่นเก่า), IV-S คือ
MIP-Search, IV-T คือ MIP-Tools / MCP Adapter, IV-Y คือ MIP-Syntax

## Build label ที่ใช้ในหน้าเหล่านี้

จาก [INDEX หัวข้อ "Model builds"](../INDEX.md#model-builds) ตัวเลขทุกตัวในหน้าเหล่านี้มี label กำกับ และไม่รวมข้าม build:
**4B NVFP4 W4A8 · llama.cpp+MIP · PC layer** (การรันผ่าน token channel, bed 4, ทุก module), **4B NVFP4 W4A8 · llama.cpp · PC layer**
(รอบ 9), **4B bf16 · vLLM · A100** (รอบ 1-8, loop rows), **4B NVFP4 W4A8 · llama.cpp+MIP · Colab L4** (frozen10),
**Flash-Next IQ2_XS · Strata-xeno** (pipeline ของ engine) ถ้าต้นทางให้ label สั้นกว่านี้ entry จะยกตามต้นทางและบอกไว้
