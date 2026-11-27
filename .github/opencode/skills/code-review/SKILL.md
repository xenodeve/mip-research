---
name: code-review
description: Review a pull request's diff for high-signal problems only - code that will not parse or run, logic that gives wrong results whatever the input, and clear breaks of the repository's own written rules (AGENTS.md / CLAUDE.md) - with every issue checked again before it is reported. Use when asked to review a pull request or a diff.
---

# Code review (high signal only)

Adapted for a single OpenCode agent from Anthropic's `code-review` plugin for Claude Code
(`anthropics/claude-plugins-official`, `plugins/code-review/commands/code-review.md`, Apache-2.0; notice and changes in
`third_party/claude-plugins-code-review/`). The upstream runs several model-specific subagents and posts inline comments; here one
agent runs the same lenses in turn and writes one report.

## Steps

1. **Read the change.** The pull request's title and description give the author's intent. The diff is `git diff HEAD^1 HEAD`
   (the checkout is the merge of the pull request into its base); list the files with `git diff --stat HEAD^1 HEAD`.
2. **Find the rules that apply.** The repository root's `AGENTS.md` (and `CLAUDE.md`, its mirror), and any `AGENTS.md` or
   `CLAUDE.md` in a directory that holds a changed file. A rule applies to a file only when the rule's file shares its path or a
   parent of it.
3. **Review in four passes,** keeping each pass's list apart:
   - **Rules, pass 1 and pass 2:** changes that break a rule from step 2. Quote the exact rule.
   - **Bugs in the diff:** read only the diff; flag only significant bugs you can confirm without context outside it.
   - **Problems in the introduced code:** security problems, incorrect logic, inside the changed code only.
4. **Flag only high-signal issues:**
   - the code will fail to parse, import or run (syntax errors, missing imports, unresolved names);
   - the code will give wrong results whatever the input (a clear logic error);
   - a clear, unambiguous break of a written rule whose text you can quote.

   Do not flag: style or quality concerns; problems that depend on particular inputs or state; subjective suggestions;
   pre-existing problems; something that looks like a bug but is correct; pedantic points a senior engineer would not raise;
   what a linter catches; general concerns (test coverage, general security) unless a written rule asks for them; a rule
   silenced in the code on purpose. If you are not certain an issue is real, do not flag it: false positives cost the reader time.
5. **Check every issue again** before it is reported: open the code and confirm the issue is true (a name said to be undefined
   really is undefined; the rule said to be broken really applies to this file and is really broken). Drop every issue that does
   not survive.
6. **Report:** each issue with its file and line (`path:line`), a short description, why it was flagged (the quoted rule, or the
   bug), and, for a small self-contained fix, the fix. If nothing survived: "No issues found. Checked for bugs and the
   repository's written rules."
