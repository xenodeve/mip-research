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
- **งบของชุดทดสอบใหม่ยังไม่ได้คำนวณ** ให้ใส่เป็น "กำลังประเมิน" แทนการเดาตัวเลข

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
