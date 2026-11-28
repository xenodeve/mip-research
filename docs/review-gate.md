# The OpenCode review gate

**Status (2026-11-28): written, not running.** The workflow is committed on a local branch and is not on `main`; GitHub
Actions on the `xenodeve` account are locked by a billing problem (every job fails at provisioning: "The job was not started
because your account is locked due to a billing issue", seen on `xenodeve/paper-shoot` run 45935982580, 2026-11-27). No run
of this workflow has happened, so nothing below is observed on this repository yet.

The rule is in `AGENTS.md` ("A merge into `main` waits for the OpenCode review", developer 2026-11-28) and `CLAUDE.md` rule 11b.

## What runs

[`.github/workflows/opencode-review.yml`](../.github/workflows/opencode-review.yml), on every pull request into `main`
(opened, new commits, reopened, marked ready):

- **Action:** `dceoy/opencode-action` v1.1.0, pinned to commit `cda16d4`. It is a third-party wrapper around OpenCode (the
  one the developer chose from the GitHub Marketplace), not the OpenCode team's own `anomalyco/opencode/github`.
- **Mode:** runtime `v1`, which runs `opencode github run`, OpenCode's own GitHub integration, with the agent `reviewer`
  that the workflow defines (no file edits, so it cannot commit to the pull request; shell only for read-only `git` commands; no
  web, no subagents; skills allowed). It comments on the pull request with its
  review. It cannot approve or request changes. The action's `review-only` mode is not used: it allows only its own
  `pr-review` skill and turns off every other skill; the `v2` runtime outside `review-only` posts nothing on a pull request.
- **Model:** `opencode-go/deepseek-v4.1-flash`, on OpenCode Go (the developer, 2026-11-29: "we switch to opencode go"; provider id
  `opencode-go`, opencode.ai/docs/go; the model from Go's list, opencode.ai/zen/go/v1/models). It needs the Go key as the secret
  `OPENCODE_API_KEY`, set by the developer (`gh secret set OPENCODE_API_KEY --repo xenodeve/mip-research`); no agent handles a key.
  Until 2026-11-29: `opencode/deepseek-v4.1-flash-free` on Zen, no key.
- **Identity (developer, 2026-11-28):** the review is posted **as the OpenCode GitHub App** (`opencode-agent`). The job's OIDC
  token (`id-token: write`) is exchanged for the App's token, which does the writing; the job's own token only reads. The App is
  installed (developer, 2026-11-28: on every repository; not checkable from here, the user's token cannot list installations).
- **Skills (developer, 2026-11-28):** before the run, `xenodeve/xeno-skills` at a pinned commit (`0d105b3`, its `main` on
  2026-11-28) is installed into the runner's `~/.config/opencode/skills`: every skill outside `skills/vendor/` (the vendored
  web-design and 3D libraries), one level deep as OpenCode requires. It goes outside the checkout on purpose, since
  `opencode github run` commits what changed in the working tree; the step fails if the tree is not clean. The prompt has the
  reviewer load `karpathy-guidelines` and `t4-dev-workflow`, use any other installed skill that fits, read `AGENTS.md` as the
  rulebook, and name the skills it loaded. To move to a newer xeno-skills, change `XENO_SKILLS_SHA` in the workflow.
- **Review skills (developer, 2026-11-28):** `code-review`, `scrutinize` and `simplify`, kept in this repository under
  `.github/opencode/skills/` (outside OpenCode's project skill paths, so a local OpenCode does not load them) and copied to the same
  global path; the reviewer runs them in that order on `git diff HEAD^1 HEAD` and reports under one heading per skill. Claude
  Code's own `/code-review` and `/simplify` ship inside Claude Code with no file to copy, so: `code-review` is adapted for one agent
  from Anthropic's Apache-2.0 `code-review` plugin (notice and changes: `third_party/claude-plugins-code-review/`); `simplify` is
  written for this review after the lenses of Claude Code's `/simplify` (reuse, simplification, efficiency, altitude), reporting
  only; `scrutinize` is the developer's own skill, copied unchanged (now public in this repository). A pull request that edits
  these files changes its own reviewer's instructions: they are read from the pull request's merge, and the review runs only for
  trusted authors.
- **Who it runs for:** a pull request from a branch of this repository by an owner, member or collaborator. A fork, another
  author or a bot makes the job **fail** on purpose (a skipped required check counts as passed); a maintainer reviews those by
  hand. A draft is not reviewed until it is marked ready.

## What "passed" means

The job turning green says only that the review was published. The gate is passed when all three hold:

1. the `opencode-review` check succeeded **on the pull request's current head commit** (a new push runs it again);
2. every finding in that review was read and checked against the code (a bot's finding is a claim until checked);
3. each finding is either fixed in the pull request or answered on it with the reason it does not hold.

A failed or cancelled run (fork, untrusted author, model unavailable, time-out) is not a pass: run it again, or the developer
waives it for that one merge.

## While Actions are locked

Nothing runs the review, so the gate cannot be met. A merge into `main` then needs the developer's word for that merge, and the
merge commit message says `opencode-review: not-run (Actions locked)`. Agents never merge or push on their own in this repository
anyway. Restoring the gate is tracked in [mip-research#28](https://github.com/xenodeve/mip-research/issues/28).

## Making it required (the developer's step, after Actions run again)

1. Fix the account's billing (the OpenCode GitHub App is installed, developer 2026-11-28: on every repository).
2. Test the workflow with the pull request that adds it: a `pull_request` workflow runs from the pull request's own head, so a
   pull request into `main` that carries the workflow runs it. Make it small: a branch off `main` with only the workflow and this
   page (`main` is 373 commits and 572 files behind `cuda-mathbackend` on 2026-11-28; a first pull request of the whole backlog
   would be far more than a free model reviews in 40 minutes). Read the check's name off the run
   (`gh pr checks <n> --repo xenodeve/mip-research`; it should be `opencode-review`), the comment the App posted and the skills
   it names; then merge.
3. Add the ruleset (public repositories can enforce rulesets on the free plan):

```sh
gh api --method POST repos/xenodeve/mip-research/rulesets --input - <<'JSON'
{
  "name": "main: OpenCode review gate",
  "target": "branch",
  "enforcement": "active",
  "conditions": { "ref_name": { "include": ["~DEFAULT_BRANCH"], "exclude": [] } },
  "rules": [
    { "type": "deletion" },
    { "type": "non_fast_forward" },
    { "type": "pull_request",
      "parameters": { "required_approving_review_count": 0, "dismiss_stale_reviews_on_push": true,
                      "require_code_owner_review": false, "require_last_push_approval": false,
                      "required_review_thread_resolution": true } },
    { "type": "required_status_checks",
      "parameters": { "strict_required_status_checks_policy": true,
                      "required_status_checks": [ { "context": "opencode-review" } ] } }
  ]
}
JSON
```

This also stops direct pushes to `main` (every change then goes through a pull request), which changes how `main` is updated
today; that is the developer's decision. Adding the required check while Actions are still locked would block every merge.

---

# ภาษาไทย: ด่าน review ของ OpenCode

**สถานะ (2026-11-28): เขียนแล้ว แต่ยังไม่ได้รัน** workflow ถูก commit ไว้บน branch ในเครื่อง ยังไม่ได้ขึ้น `main` และ GitHub Actions
ของบัญชี `xenodeve` ยังถูกล็อกเพราะปัญหา billing ทุก job ล้มตั้งแต่ขั้นจัดสรรเครื่อง ("The job was not started because your account is
locked due to a billing issue" เห็นใน run 45935982580 ของ `xenodeve/paper-shoot` วันที่ 2026-11-27) workflow นี้ยังไม่เคยรันเลย
ทุกอย่างด้านล่างจึงยังไม่ได้เห็นจริงบน repo นี้

กฎอยู่ใน `AGENTS.md` ("A merge into `main` waits for the OpenCode review" ผู้พัฒนา 2026-11-28) และ `CLAUDE.md` ข้อ 11b

## สิ่งที่รัน

[`.github/workflows/opencode-review.yml`](../.github/workflows/opencode-review.yml) รันกับทุก pull request ที่เข้า `main`
(เปิดใหม่ มี commit ใหม่ เปิดซ้ำ หรือเปลี่ยนจาก draft เป็นพร้อม)

- **Action:** `dceoy/opencode-action` v1.1.0 pin ที่ commit `cda16d4` เป็นตัวครอบ OpenCode ของบุคคลที่สาม (ตัวที่ผู้พัฒนาเลือกจาก
  GitHub Marketplace) ไม่ใช่ `anomalyco/opencode/github` ของทีม OpenCode เอง
- **โหมด:** runtime `v1` ซึ่งรัน `opencode github run` (ตัวเชื่อม GitHub ของ OpenCode เอง) ด้วย agent `reviewer` ที่ workflow กำหนดเอง
  (แก้ไฟล์ไม่ได้ จึง commit เข้า PR ไม่ได้ ใช้ shell ได้เฉพาะคำสั่ง `git` แบบอ่าน ไม่มีเว็บ ไม่มี subagent ใช้ skill ได้) ผล review โพสต์เป็นคอมเมนต์ใน PR approve หรือ request changes ไม่ได้
  ไม่ใช้โหมด `review-only` ของ action เพราะโหมดนั้นอนุญาตแค่ skill `pr-review` ของมันเองและปิด skill อื่นทั้งหมด ส่วน runtime `v2`
  นอกโหมด `review-only` ไม่โพสต์อะไรเลยบน PR
- **โมเดล:** `opencode-go/deepseek-v4.1-flash` บน OpenCode Go (ผู้พัฒนา 2026-11-29: "เราจะเปลี่ยนไปใช้ opencode go"; provider id `opencode-go`
  ตาม opencode.ai/docs/go; model จากรายการของ Go ที่ opencode.ai/zen/go/v1/models) ต้องใช้ key ของ Go เป็น secret `OPENCODE_API_KEY` ซึ่งผู้พัฒนาตั้งเอง
  (`gh secret set OPENCODE_API_KEY --repo xenodeve/mip-research`) agent ไม่แตะ key ก่อน 2026-11-29 ใช้ `opencode/deepseek-v4.1-flash-free` บน Zen ไม่ต้องใช้ key
- **ตัวตนผู้โพสต์ (ผู้พัฒนา 2026-11-28):** review โพสต์ **ในชื่อ OpenCode GitHub App** (`opencode-agent`) โดยเอา OIDC token ของ job
  (`id-token: write`) ไปแลกเป็น token ของ App ซึ่งเป็นตัวเขียน ส่วน token ของ job ใช้แค่อ่าน App ติดตั้งแล้ว
  (ผู้พัฒนา 2026-11-28: ทุก repo; ตรวจจากที่นี่ไม่ได้ เพราะ token ของผู้ใช้ดูรายการ installation ไม่ได้)
- **Skill (ผู้พัฒนา 2026-11-28):** ก่อนรัน ติดตั้ง `xenodeve/xeno-skills` ที่ commit ที่ pin ไว้ (`0d105b3` คือ `main` ของมันเมื่อ 2026-11-28)
  ลงใน `~/.config/opencode/skills` ของ runner ทุก skill ยกเว้นใน `skills/vendor/` (คลัง web design และ 3D) วางลึกชั้นเดียวตามที่ OpenCode
  กำหนด ตั้งใจวางนอก checkout เพราะ `opencode github run` จะ commit สิ่งที่เปลี่ยนใน working tree และ step นี้จะล้มถ้า tree ไม่สะอาด
  prompt ให้ reviewer โหลด `karpathy-guidelines` กับ `t4-dev-workflow` ใช้ skill อื่นที่เข้ากับงาน อ่าน `AGENTS.md` เป็นกฎหลัก และบอกชื่อ skill
  ที่โหลด ถ้าจะอัปเดต xeno-skills ให้แก้ `XENO_SKILLS_SHA` ใน workflow
- **Skill สำหรับ review (ผู้พัฒนา 2026-11-28):** `code-review`, `scrutinize` และ `simplify` เก็บใน repo นี้ที่ `.github/opencode/skills/`
  (อยู่นอก path skill ของโปรเจกต์ที่ OpenCode ค้นหา OpenCode ในเครื่องจึงไม่โหลด) แล้วคัดลอกไปที่ path ส่วนกลางเดียวกัน reviewer รันตามลำดับนี้บน
  `git diff HEAD^1 HEAD` และรายงานแยกหัวข้อตาม skill `/code-review` กับ `/simplify` ของ Claude Code ฝังมากับ Claude Code ไม่มีไฟล์ให้คัดลอก จึง:
  `code-review` ดัดแปลงให้ใช้ agent เดียวจาก plugin `code-review` ของ Anthropic (Apache-2.0, notice และสิ่งที่เปลี่ยน:
  `third_party/claude-plugins-code-review/`); `simplify` เขียนขึ้นใหม่สำหรับ review นี้ตามมุมมองของ `/simplify` (ใช้ของที่มีอยู่, ทำให้ง่ายขึ้น,
  ประสิทธิภาพ, ระดับของโค้ด) รายงานอย่างเดียว; `scrutinize` เป็น skill ของผู้พัฒนาเอง คัดลอกโดยไม่แก้ (ตอนนี้เปิดสาธารณะใน repo นี้แล้ว)
  PR ที่แก้ไฟล์เหล่านี้จะเปลี่ยนคำสั่งของ reviewer ของตัวเอง เพราะอ่านจาก merge ของ PR และ review รันให้เฉพาะผู้เขียนที่ได้รับความไว้ใจ
- **รันให้ใคร:** PR จาก branch ใน repo นี้ โดย owner, member หรือ collaborator ถ้าเป็น fork, ผู้เขียนอื่น หรือ bot job จะ **ล้ม** โดยตั้งใจ
  (check ที่ถูก skip นับว่าผ่าน) ให้ผู้ดูแลตรวจเอง draft จะยังไม่ถูก review จนกว่าจะเปลี่ยนเป็นพร้อม

## "ผ่าน" หมายถึงอะไร

job เป็นสีเขียวบอกแค่ว่า review ถูกโพสต์แล้ว ด่านนี้ถือว่าผ่านเมื่อครบทั้งสามข้อ

1. check `opencode-review` สำเร็จ **บน commit หัวปัจจุบันของ PR** (push ใหม่จะรันซ้ำ)
2. ทุก finding ใน review นั้นถูกอ่านและตรวจกับโค้ดจริงแล้ว (finding ของ bot เป็นแค่ข้ออ้างจนกว่าจะตรวจ)
3. ทุก finding ถูกแก้ใน PR หรือตอบใน PR พร้อมเหตุผลว่าทำไมไม่จริง

run ที่ล้มหรือถูกยกเลิก (fork, ผู้เขียนที่ไม่ได้รับความไว้ใจ, โมเดลใช้ไม่ได้, หมดเวลา) ไม่นับว่าผ่าน ให้รันใหม่ หรือผู้พัฒนายกเว้นให้เฉพาะการ merge ครั้งนั้น

## ระหว่างที่ Actions ถูกล็อก

ไม่มีอะไรรัน review ได้ ด่านนี้จึงผ่านไม่ได้ การ merge เข้า `main` ต้องได้คำอนุญาตจากผู้พัฒนาสำหรับการ merge ครั้งนั้น และข้อความ merge commit
ต้องเขียนว่า `opencode-review: not-run (Actions locked)` ใน repo นี้ agent ไม่ merge หรือ push เองอยู่แล้ว งานเปิดด่านกลับมาถูกติดตามใน [mip-research#28](https://github.com/xenodeve/mip-research/issues/28)

## ทำให้เป็นด่านบังคับ (ขั้นของผู้พัฒนา หลัง Actions กลับมารันได้)

1. แก้ billing ของบัญชี (OpenCode GitHub App ติดตั้งแล้ว ผู้พัฒนา 2026-11-28: ทุก repo)
2. ทดสอบ workflow ด้วย PR ที่เพิ่ม workflow นี้เอง: workflow แบบ `pull_request` รันจากหัวของ PR นั้น PR เข้า `main` ที่มี workflow อยู่จึงรันมัน
   ทำให้เล็ก: branch จาก `main` ที่มีแค่ workflow กับหน้านี้ (วันที่ 2026-11-28 `main` ตามหลัง `cuda-mathbackend` 373 commit 572 ไฟล์ PR แรกที่รวมงานค้างทั้งหมด
   ใหญ่เกินกว่าโมเดลฟรีจะ review ได้ใน 40 นาที) อ่านชื่อ check จาก run (`gh pr checks <n> --repo xenodeve/mip-research` ควรเป็น `opencode-review`)
   คอมเมนต์ที่ App โพสต์ และ skill ที่มันบอกว่าโหลด แล้วจึง merge
3. เพิ่ม ruleset ตามคำสั่งในส่วนภาษาอังกฤษด้านบน (repo สาธารณะบังคับ ruleset ได้ใน plan ฟรี)

ruleset นี้ยังห้าม push ตรงเข้า `main` ด้วย (ทุกการเปลี่ยนต้องผ่าน PR) ซึ่งเปลี่ยนวิธีอัปเดต `main` ที่ใช้อยู่ตอนนี้ เป็นการตัดสินใจของผู้พัฒนา
ถ้าเพิ่ม required check ตอนที่ Actions ยังถูกล็อก การ merge ทุกครั้งจะติดค้าง
