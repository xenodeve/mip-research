# ข้อปรับปรุง abstract ขอใช้ LANTA (MIP + DKV), 2026-12-11

ส่งให้ agent ที่แก้ abstract นำไปปรับฉบับ "การแก้ไขครั้งถัดมา" ทุกข้อด้านล่างผู้พัฒนาตัดสินแล้วในวันที่ 2026-12-10 ถึง 2026-12-11 และบันทึกไว้ในแถว Q10 ของ
[modules master plan](2026-12-02-modules-master-plan.md) ถ้าข้อความตรงไหนขัดกับแถว Q10 ให้ยึดแถว Q10 เป็นหลัก ส่วนของ DKV ไม่อยู่ในเอกสารนี้
ให้คงตามเดิม

## 1. ลักษณะของงานใน phase นี้
- เป็น **batch benchmark แบบ offline** ไม่ได้วัด performance หรือความเร็วของ engine
- รัน **ชุดทดสอบเต็มชุด** ผลของ MIP ที่ผ่านมาวัดบนข้อที่คัดเลือกมา ผู้อ่านจึงใช้เป็นผลระดับชุดทดสอบไม่ได้ เหตุผลนี้คือความจำเป็นข้อแรกของการขอใช้เครื่อง

## 2. คำถามหลัก: MIP กู้คืนความสามารถที่เสียไปจากการ quantize ได้แค่ไหน
- เน้น **model ขนาดเล็กและกลาง** รวมถึง model ที่ quantize หนัก
- แต่ละ model รัน 3 แบบ บนโจทย์และ seed ชุดเดียวกัน (จับคู่รายข้อ):
  1. base (bf16) ไม่มี MIP ใช้เป็นเพดาน
  2. quantize ไม่มี MIP
  3. quantize พร้อม MIP
- **base ของแต่ละ model คือ checkpoint ที่ผู้สร้างปล่อยออกมาในความละเอียดสูงสุด** ไม่ใช่ bf16 เสมอไป เพราะ gpt-oss-20b ปล่อย expert เป็น MXFP4 และ Inkling-2-Mini ปล่อยเป็น NVFP4 + MXFP8 ไฟล์ BF16 ของ Inkling เป็นแค่การแปลงขึ้น จึงใช้เป็นเพดานไม่ได้ ใน abstract ให้เขียนว่า "bf16 or the vendor's released-precision base checkpoints"
- **อัตรากู้คืน = (ถูกของ 3 − ถูกของ 2) ÷ (ถูกของ 1 − ถูกของ 2)** รายงานคู่กับ sign test แบบจับคู่ (one-sided, p < 0.05) ทั้งคะแนนจาก rule และจาก reader
- precision ที่ทดสอบ:
  - **8-bit** เสียน้อยมาก ใช้เป็นจุดอ้างอิง
  - **4-bit** (Q4_K_M / NVFP4)
  - **3-bit และ 2-bit** (Unsloth UD-Q2/Q3, ISTA-DASLab GSQ IQ2/IQ3)
- module ที่ใช้สาธิตมีสองตัว:
  - **MIP-Antiloop:** งานปี 2026 พบว่า quantize หนักทำให้ model คิดยาวขึ้นและวน loop มากขึ้น
  - **MIP-Math:** ความผิดพลาดของ model FP4 กระจุกอยู่ที่ token ตัวเลขและเครื่องหมายคำนวณ

## 3. การทดสอบข้ามตระกูล: สิ่งที่วัดและสิ่งที่ไม่ได้วัด
- **สิ่งที่วัด:** แกนของ MIP คือขั้นตอนการแทรกแซง token stream (อ่าน stream, ย้อนกลับ, steer, ban, close) ใช้กับทุก model โดยไม่เขียนโค้ดใหม่ต่อ model ส่วนที่ขึ้นกับ model เช่น tokenizer, chat template และเครื่องหมายเปิดปิดการคิด อ่านจากไฟล์ของ model เอง
- **ขอบเขตของการทดสอบ:** ยึดเฉพาะอาการที่ทุก model มีร่วมกัน คือคณิตศาสตร์และการวน loop module สาธิตจึงรันได้โดยไม่ต้องแก้ คำถามที่ตอบคือแกนยังแทรกแซงได้ดีเหมือนเดิมไหมเมื่อเปลี่ยนตระกูล
- **ห้ามเขียนว่า module ใช้ได้กับทุก model โดยไม่ต้องปรับ** เพราะผู้พัฒนา module เขียนให้เจาะจงตระกูลได้ และการทดสอบนี้ไม่ได้วัดเรื่องนั้น
- ตัวชี้วัดการตอบสนองต่อ MIP ของแต่ละ model (เทียบกับ 4B ตัวหลัก):
  - จำนวน loop
  - ค่าที่ steer ถูกเก็บไว้หรือถูกย้อนทิ้ง
  - อัตราการสงสัยค่าซ้ำ
  - คำตอบที่จบด้วย length
  - **token ที่ใช้ เพิ่มหรือลดเพราะอะไร** แยกระหว่างผลจากการแทรกแซงกับผลจาก path ที่ต่างกันเอง

## 4. รายชื่อ model (แทนรายการเดิมทั้งหมด)

| ตระกูล | model | ขนาด | หมายเหตุ |
|---|---|---|---|
| Qwen | Qwen3.5-4B | 4.7B dense | model ต้นแบบที่ใช้พัฒนา MIP ผลเดิมวัดบน NVFP4 W4A8 |
| Qwen | Qwen3.8-27B | 27.8B dense | model กลางของตระกูลเดิม |
| OpenAI | gpt-oss-20b | 20.9B MoE (active 3.6B) | ใช้ harmony channel |
| Google | Gemma-4-26B-A4B-it | 25.2B MoE (active 3.8B) | ต้องเปิด `enable_thinking` |
| Thinking Machines | Inkling-2-Mini | 26.4B MoE (active 3.4B) | ตัวที่ปล่อยออกมาเป็น NVFP4 และ card ของ model ระบุเองว่าติด reasoning loop |
| Mistral (ไม่บังคับ) | Ministral-3-8B-Reasoning-2512 | 8.9B dense | ใช้ `[THINK]` |

- ทุกตัวใช้ license Apache-2.0
- model กลางเลือกแบบ MoE เพราะได้ tok/s ดีกว่า
- **ตัดออก:**
  - DeepSeek-V4/V4.1-Flash: ต้องพึ่ง Engram และ hardware ที่เราควบคุมไม่ได้
  - Phi-4-reasoning: context 32K ไม่พอสำหรับชุดยาก
  - model ขนาดใหญ่ทั้งหมด: phase นี้ไม่ต้องใช้
- **ผลเดิมของ Qwen3.8-Flash-Next บน Strata engine ห้ามใช้เป็น baseline** เพราะวัดก่อนการแทรกแซงชุดปัจจุบัน

## 5. ชุดทดสอบ (แทนรายการเดิมทั้งหมด)

| ชุด | จำนวนข้อ | ใช้แสดงอะไร |
|---|---|---|
| MATH-500 | 500 | ชุดหลัก การคำนวณระหว่างทางให้ MIP-Math ทำงาน (รายงานระดับ 5 แยก) |
| AIME 2024 + 2025 | 60 (4+ seed) | ชุดที่ยากที่สุด model คิดยาวและวน loop บ่อย เป็นสนามหลักของ Antiloop |
| GPQA-Diamond | 198 | วิทยาศาสตร์ระดับบัณฑิต แสดงว่า Antiloop ช่วยได้นอกคณิต ส่วน MIP-Math ช่วยได้เฉพาะข้อที่ต้องคำนวณ |
| GSM8K (เฉพาะกรณี) | 1,319 | ใช้เฉพาะการกู้คืนที่ 2-3 bit ซึ่ง model เสียความสามารถจนชุดง่ายนี้มีช่องให้กู้ |

- **ตัดออก:** DeepMind Mathematics, CRUXEval, code-output 1,000+ (py2gen), LiveCodeBench
  - DeepMind: ส่วนใหญ่เป็นการคำนวณตายตัวข้อเดียว วัดได้แค่ว่า software ตอบแทน ไม่ได้แสดงว่า MIP นำทางการคิดของ model
  - ชุดที่เหลือ: เป็นงานของ Sandbox หรือการเขียนโค้ด อยู่นอกขอบเขต paper นี้
- **อ้างอิงจำนวนชุด:** การสำรวจ 17 paper พบค่ากลาง 5 ชุด (ช่วง 3-13) ชุด MATH-500 + AIME + GPQA-Diamond คือชุดมาตรฐานของงาน reasoning เช่น s1 (EMNLP 2025) และ "Quantization Hurts Reasoning?" (COLM 2025)
- **GPQA-Diamond เป็นชุด gated** ห้ามเผยแพร่ข้อความโจทย์

## 6. weight, engine และการรัน
- **weight:** แก้จาก "bf16 เท่านั้น" เป็น "base แบบ bf16 + build ที่ quantize แล้ว (GGUF จาก Unsloth, ISTA-DASLab, ggml-org)"
- **engine:** MIP server คือ **llama.cpp ที่แก้ไขแล้ว** (เพิ่ม MIP channel) ต้อง rebase ขึ้นไปบน llama.cpp b12611 ขึ้นไปก่อน เพื่อให้รัน Inkling-2-Mini ได้ถูกต้อง
- **ที่คงไว้ตามเดิม:**
  - Slurm บน node เดียว ใช้ 1-4 GPU
  - process คุยกันผ่าน localhost
  - **ไม่มีโค้ดที่ model เขียนถูกรันบน cluster**
- **การแทรกแซงทุกครั้งทำใน token stream** ห้ามเขียนถึงการหยุด engine แล้วแทรกข้อความผ่าน HTTP (stop-and-insert) ว่าเป็นวิธีหรือต้นทุนของ MIP

## 7. hardware และงบ (108 CU, 1 CU = A100 1 ชั่วโมง, ใช้เต็ม node = 4 CU/ชั่วโมง)
- **node ของ LANTA:** HPE Cray EX235n, A100 **40GB** 4 ใบ, AMD EPYC 7713 64 core, RAM 512 GB (TOP500 system 180125 และเอกสารของ ThaiSC)
- **การรันคู่ขนาน:** รันหลาย model พร้อมกันได้ ใบละ 1 model ช่วยลดเวลา แต่ไม่ลด CU
- **model MoE** ย้ายบาง expert ไปไว้ใน RAM ได้ ตัวอย่าง Q8 ที่ใส่ A100 40GB ได้: Gemma-4-26B-A4B 26.9 GB, Inkling-2-Mini 22.9-27.8 GB
- **แบ่งงานเพื่อประหยัด CU:**
  - งานที่ PC ของผู้พัฒนารันได้ (RTX 5060 Ti 16 GB + RTX 4070 SUPER 12 GB, RAM 48 GB) รันบน PC ก่อน ได้แก่ 4B ทุก precision และ build quantize ของ model กลางที่ offload ได้
  - LANTA รับ **base bf16 ของ model กลาง** และ Qwen3.8-27B ที่ Q8
- **ตัวเลขที่วัดแล้ว:**
  - A100 40GB ที่รัน 4B พร้อม MIP ได้ราว 0.9M token ต่อ A100-ชั่วโมง (248.6 tok/s ที่ 72 คำตอบพร้อมกัน, GPU ทำงาน 25%, คอขวดอยู่ที่ host)
  - MATH-500 ใช้ราว 31.9 A100-ชั่วโมงต่อ model (2 arm × 2 seed ที่ความเร็วของ 4B) จาก `results/lanta/token-budget-4b.json`
- **งบของชุดทดสอบใหม่คำนวณแล้ว:** ดูหัวข้อ "CU budget (MIP)" ท้ายไฟล์และ `results/lanta/cu-budget-mip.json`

## 8. baseline และวิธีวัดที่ reviewer คาดหวัง
- **baseline หลัก:** Lotfi et al. (NeurIPS 2026 oral) ใช้ logit penalty แบบไม่ต้อง train แก้ปัญหาการคิดยาวเกินไปของ model ที่ quantize แล้ว เป็นปัญหาเดียวกับที่ MIP-Antiloop แก้
- **ข้อเสนอ (ยังไม่ตัดสิน):** self-consistency ที่ใช้ compute เท่ากัน ตามแนวที่ Huang et al. (ICLR 2024) ใช้
- **สถิติ:**
  - จับคู่รายข้อและราย seed
  - ใช้ sign test
  - รายงานคำตอบแยก 3 ประเภท: ที่ model ทำเอง, ที่ software นำทาง, ที่ software เขียนเอง

## 9. ห้ามเขียนใน abstract
- ห้ามเขียนว่า "ไม่ใช่ความสามารถของ LLM อย่างเดียว" ในลักษณะข้อจำกัด เพราะผลของระบบ (model + MIP) คือผลที่งานนี้ต้องการ
- ห้ามอ้างผลจากชุดคัดเลือก (เช่น fresh94) ว่าเป็นผลระดับชุดทดสอบ
- ห้ามอ้างตัวเลขที่ถูกถอนใน `docs/ERRATA.md`

## 10. เหตุผลที่ต้องใช้ A100 ของ LANTA (ต้องเขียนให้เห็นใน abstract)
- **base 16-bit ของ model กลางใหญ่เกินการ์ดผู้บริโภค:** Qwen3.8-27B bf16 ราว 55.6 GB, Gemma-4-26B-A4B bf16 51.6 GB ต้องใช้ A100 40GB 2 ใบต่อ job; PC ของผู้พัฒนามี VRAM รวม 28 GB และ dense 27B ที่ offload ไป RAM ช้าเกินจะรันชุดเต็ม
- **ชุดเต็มที่ context เต็มและหลายคำตอบพร้อมกัน:** ต้องใช้หน่วยความจำของ A100 สำหรับ KV ของทุกคำตอบที่รันอยู่ (MATH-500 ราว 31.9 A100-ชั่วโมงต่อ model ที่ความเร็วของ 4B)
- **build ที่ quantize แล้วรันบน PC ของทีมเอง** LANTA รับเฉพาะส่วนที่ PC รันไม่ได้
- ประโยคเสนอ: "The 16-bit base checkpoints of the 26B-28B models (about 52-56 GB of weights) exceed consumer GPU memory and need two A100 40GB GPUs per job, and full-suite runs keep many long-context sequences in flight; quantized builds are run on our own consumer GPUs, so LANTA carries only the base-checkpoint ceilings and the runs our hardware cannot hold."

## 11. ผลทั้งหมดมาจาก A100 ของ LANTA (ผู้พัฒนา, 2026-12-11, แทนข้อ 7 และข้อ 10 ส่วนที่ว่ารัน build quantize บน PC)
- ทุกแบบที่รายงานผล (base, quantize, quantize + MIP) รันบน A100 ของ LANTA ระบบเดียวกัน เพื่อลดเวลาและลดข้อกังขาว่าผลมาจากต่างระบบ
- PC ของทีมใช้เฉพาะการพัฒนาและการทดลองนำร่อง ไม่ใช้เป็นผลที่รายงาน
- ใน abstract ให้ตัดวลี "where local hardware is insufficient" และประโยค "quantized builds that fit locally are executed on our own consumer GPUs, so LANTA carries only ..." แทนด้วยเหตุผลเรื่องระบบเดียวกัน
- ผลต่องบ: ทุกแบบขึ้น LANTA ทำให้ CU เพิ่มมาก ต้องคำนวณงบใหม่ก่อนยื่น และตัดจำนวน precision / seed / model ให้พอดีงบ

## 12. ครอบคลุม MIP module อื่นที่กำลังพัฒนา เพื่อไม่ต้องขออนุญาตใหม่ (ผู้พัฒนา, 2026-12-11)
- abstract ต้องระบุ module ทั้งหมดและชุดทดสอบของแต่ละตัว: MIP-Search (PopQA, SimpleQA; ดัชนี Wikidata/Wikipedia snapshot แบบ offline บน storage ของ LANTA), MIP-Tools / MCP Adapter และ MIP-Syntax (BFCL, JSONSchemaBench; tool server จำลองบน localhost ไม่เรียก API ภายนอก), MIP-Sandbox (CRUXEval, code-output prediction, LiveCodeBench)
- **MIP-Sandbox รันโค้ดที่ model เขียน** ขัดกับประโยค "no model-generated code ... executed on the cluster" ในฉบับปัจจุบัน ต้องเลือกอย่างใดอย่างหนึ่งก่อนยื่น: (ก) ประกาศว่ารันใน sandbox ที่ไม่มี network, filesystem อ่านอย่างเดียวนอก scratch ของ job, จำกัดเวลาและหน่วยความจำ; หรือ (ข) คงข้อห้ามไว้ แล้ว Sandbox รันนอก LANTA (ทดสอบ Sandbox บน LANTA ไม่ได้)

## CU budget (MIP)

Source: [`results/lanta/cu-budget-mip.json`](../../results/lanta/cu-budget-mip.json), computed 2026-12-11 on the CPU, no engine run. 1 CU = 1 A100-40GB hour.

**English.** The plan of Q10 (every reported arm on the LANTA A100: per model a base control and, at each of 8, 4, 3 and 2 bit, a quantized control and a quantized + MIP arm; MATH-500 x 2 seeds, AIME 2024+2025 x 4, GPQA-Diamond x 2, GSM8K x 2 at 2-3 bit only) costs about **2,400 A100-hours for the five required models** (Qwen3.5-4B, Qwen3.8-27B, gpt-oss-20b, Gemma-4-26B-A4B, Inkling-2-Mini; the optional Ministral-3-8B adds about 430), plus 9.4 for the module rows on the 4B: about **22 times the 108 CU**, and the corner values (614 to 11,300) all stay above 108 by a wide margin.

- **Measured (4B NVFP4 W4A8 + MIP, stored records):** 0.9M generated tokens per A100-hour (248.6 tok/s at 72 in flight, GPU 25 % busy, host-bound); tokens per answer, control MATH-500 13,941 (composite; L3-4 11,083, L5 21,749), MIP arm about 1.05x control; Search PopQA+SimpleQA 300 q at 4,275 (control, clean first pass, 600 answers) / 4,136 (the `antiloop` arm, 600 answers); BFCL AST 291 q at 223 (control only); JSONSchemaBench 129 q at 6,039 (control only). The two stored bf16 samples read 0.66-0.72x the NVFP4 tokens.
- **Not measured, assumed:** AIME 40,000 (30,000-55,000) and GPQA 14,000 (9,000-20,000) and GSM8K 3,500 (1,500-7,000) tokens per answer for the 4B NVFP4; every other model's tokens (as a share of the 4B's NVFP4 mean at its own base precision: 27B 0.55, gpt-oss 0.30, Gemma 0.45, Inkling 0.65, Ministral 0.55, each with a 2-3x range); 8 / 4 / 3 / 2-bit tokens at 1.05 / 1.40 / 1.70 / 2.20 of base; and every speed except the 4B's. Speed model for the others: 218 ms host + GPU time scaled by active parameters (MoE x1.5, Inkling x2 for its 3x middle layers, 2-GPU layer split x1.2, divided by the GPUs per job), range from no overlap with a 0.6 factor to full overlap with the 4B's 290 ms step; the 27B and Gemma bf16 bases use 2 GPUs per job.
- **A100-hours at the central assumption, whole plan (low-high in the JSON):** Qwen3.5-4B 382, Qwen3.8-27B 856, gpt-oss-20b 217, Gemma-4-26B-A4B 372, Inkling-2-Mini 563; by suite for the 4B 152 (MATH-500), 105 (AIME), 60 (GPQA), 65 (GSM8K); by precision the 4B costs 30 (base), 49 (8-bit), 65 (4-bit), 104 (3-bit), 135 (2-bit), since low bits lengthen the answers. The ranges are very wide (27B 186 to 4,314) because no non-4B number is measured.
- **Trimmed, fitting 108 at the central value, including the 9.4 h of module rows, all at the measured speed (no throughput lever assumed):** T1 4B + gpt-oss-20b, base + 4-bit + 2-bit (gpt-oss's 4-bit control dropped: it is its base checkpoint), AIME x 4 seeds only: 101.5 h; loses MATH-500, GPQA, GSM8K, 8/3-bit, the 27B, Gemma, Inkling, and every AIME token count in it is assumed. T2 4B only, base + 4/3/2-bit, MATH-500 x 1 + AIME x 1: 95.8 h; loses every cross-family result. T3 four families (4B, gpt-oss, Gemma, Inkling), base + 2-bit, AIME x 2: 90.8 h; loses the 27B, MATH-500, GPQA, GSM8K and the 8/4/3-bit curve. T4 all five models, base + 4-bit + 2-bit, AIME x 1: 102.4 h; 1 seed on 60 rows. More processes per GPU is not a rescue: even with every model at its ceiling (4B about 2, MoE 1.4-1.9, the 27B and every 2-GPU job 1) the full plan is about 1,830 h, 17 times the budget; the ceiling is unmeasured.
- **Needed before the request:** a throughput probe on LANTA as the first stage (processes per GPU, tok/s per model); the cut is to drop 8-bit and 3-bit, GSM8K and GPQA, keep AIME and at most 1 seed of MATH-500, and to say that the 27B is the costliest model per token and fits only in the T4 shape.

**ไทย.** แผนใน Q10 (ทุก arm ที่รายงานรันบน A100 ของ LANTA: ต่อ model มี base control และที่ 8, 4, 3, 2 bit แบบละ control กับ MIP; MATH-500 x 2 seed, AIME x 4, GPQA-Diamond x 2, GSM8K x 2 เฉพาะ 2-3 bit) ใช้ราว **2,400 A100-ชั่วโมง สำหรับ 5 model ที่ต้องมี** (Ministral-3-8B ที่ไม่บังคับเพิ่มราว 430) บวกแถว module บน 4B อีก 9.4 รวมราว **22 เท่าของ 108 CU** และค่าขอบล่างสุด (614 ถึง 11,300) ก็ยังเกิน 108 มาก

- **วัดแล้ว (4B NVFP4 W4A8 + MIP จากบันทึกที่เก็บไว้):** 0.9M token ต่อ A100-ชั่วโมง (248.6 tok/s ที่ 72 คำตอบพร้อมกัน GPU ทำงาน 25% คอขวดที่ host) token ต่อคำตอบของ control: MATH-500 13,941 (L3-4 11,083, L5 21,749) arm MIP ราว 1.05 เท่า; Search PopQA+SimpleQA 300 ข้อ 4,275 (control รอบแรกที่สะอาด 600 คำตอบ) / 4,136 (arm `antiloop` 600 คำตอบ); BFCL AST 291 ข้อ 223 (control อย่างเดียว); JSONSchemaBench 129 ข้อ 6,039 (control อย่างเดียว) ตัวอย่าง bf16 ที่เก็บไว้สองชุดได้ 0.66-0.72 เท่าของ token NVFP4
- **ยังไม่ได้วัด ตั้งสมมติฐาน:** token ต่อคำตอบของ 4B NVFP4 บน AIME 40,000 (30,000-55,000), GPQA 14,000 (9,000-20,000), GSM8K 3,500 (1,500-7,000); token ของ model อื่นทุกตัว (เป็นสัดส่วนของค่าเฉลี่ย NVFP4 ของ 4B ที่ precision base ของตัวเอง: 27B 0.55, gpt-oss 0.30, Gemma 0.45, Inkling 0.65, Ministral 0.55 แต่ละตัวมีช่วง 2-3 เท่า); 8 / 4 / 3 / 2 bit ที่ 1.05 / 1.40 / 1.70 / 2.20 เท่าของ base; และความเร็วทุกตัวยกเว้น 4B แบบจำลองความเร็วของตัวอื่น: host 218 ms + เวลา GPU ปรับตาม active parameter (MoE x1.5, Inkling x2 เพราะ layer กลาง 3 รอบ, แบ่ง layer 2 GPU x1.2, หารด้วยจำนวน GPU ต่อ job) ช่วงตั้งแต่ไม่ซ้อนกันคูณ 0.6 ถึงซ้อนกันเต็มที่ที่ step 290 ms ของ 4B; base bf16 ของ 27B และ Gemma ใช้ 2 GPU ต่อ job
- **A100-ชั่วโมงที่ค่ากลาง ทั้งแผน (ช่วง low-high อยู่ใน JSON):** Qwen3.5-4B 382, Qwen3.8-27B 856, gpt-oss-20b 217, Gemma-4-26B-A4B 372, Inkling-2-Mini 563; 4B แยกตามชุด 152 (MATH-500), 105 (AIME), 60 (GPQA), 65 (GSM8K); แยกตาม precision 30 (base), 49 (8-bit), 65 (4-bit), 104 (3-bit), 135 (2-bit) เพราะ bit ต่ำทำให้คำตอบยาวขึ้น ช่วงกว้างมาก (27B 186 ถึง 4,314) เพราะไม่มีตัวเลขของ model อื่นที่วัดจริงเลย
- **ตัดให้พอดี 108 ที่ค่ากลาง รวม 9.4 ชั่วโมงของแถว module ทั้งหมดที่ความเร็วที่วัดแล้ว (ไม่สมมติตัวช่วย throughput):** T1 4B + gpt-oss-20b, base + 4-bit + 2-bit (ตัด control 4-bit ของ gpt-oss เพราะคือ checkpoint base ของมัน), AIME 4 seed อย่างเดียว: 101.5 ชั่วโมง เสีย MATH-500, GPQA, GSM8K, 8/3-bit, 27B, Gemma, Inkling และจำนวน token ของ AIME ทุกตัวเป็นสมมติฐาน; T2 4B ตัวเดียว base + 4/3/2-bit, MATH-500 x 1 + AIME x 1: 95.8 ชั่วโมง เสียผลข้ามตระกูลทั้งหมด; T3 สี่ตระกูล (4B, gpt-oss, Gemma, Inkling) base + 2-bit, AIME x 2: 90.8 ชั่วโมง เสีย 27B, MATH-500, GPQA, GSM8K และเส้นโค้ง 8/4/3-bit; T4 ครบ 5 model base + 4-bit + 2-bit, AIME x 1: 102.4 ชั่วโมง 1 seed บน 60 ข้อ การรันหลาย process ต่อ GPU ไม่ช่วยให้พอ: แม้ทุก model ถึงเพดาน (4B ราว 2, MoE 1.4-1.9, 27B และ job 2 GPU เท่ากับ 1) แผนเต็มยังราว 1,830 ชั่วโมง คือ 17 เท่าของงบ และเพดานนี้ยังไม่ได้วัด
- **ต้องทำก่อนยื่น:** ขั้นแรกบน LANTA เป็นการวัด throughput (กี่ process ต่อ GPU, tok/s ต่อ model); การตัดคือเอา 8-bit กับ 3-bit, GSM8K และ GPQA ออก คง AIME กับ MATH-500 อย่างมาก 1 seed และบอกว่า 27B แพงที่สุดต่อ token และอยู่ได้เฉพาะรูปแบบ T4
