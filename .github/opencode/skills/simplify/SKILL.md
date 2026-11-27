---
name: simplify
description: Review a pull request's changed code for quality only - reuse of what already exists, simpler forms, wasted work, and code written at the wrong level - and report each with the change that would fix it. Does not hunt for bugs (code-review does) and edits nothing. Use when asked to review a pull request or a diff for simplification.
---

# Simplify (report only)

Written for this repository's OpenCode review (2026-11-28) after the lenses of Claude Code's `/simplify` command, whose text is not
published; nothing of it is copied. In a review it reports; it never edits, commits or pushes.

The diff is `git diff HEAD^1 HEAD` (the checkout is the merge of the pull request into its base). Read the changed code, and the
code beside it that it calls or duplicates.

## Four lenses, each finding with file, line and the change

1. **Reuse.** The change writes something the repository already has: a helper, a constant, a parser, a test fixture. Name the
   existing one (`path:line`) and show the call that replaces the new code. Search before claiming it exists.
2. **Simplification.** The same behaviour in fewer moving parts: a branch that can never be taken, a flag nobody sets, an
   abstraction with one caller, an option nobody asked for, a copy of a block that differs in one value, a long condition that a
   named helper or an early return makes plain. Show the simpler form; it must behave the same on every input the code can get.
3. **Efficiency.** Work done more often than needed: a file read or parsed inside a loop, a search repeated over the same data, a
   whole list built where one value is used, an expensive call whose result is thrown away. Say what it costs (per row, per token,
   per call) and the change.
4. **Altitude.** Code at the wrong level: a rule that belongs in the shared reader written into one caller, a special case for one
   test row or data set instead of the general case, a constant with no source beside it, logic in a script that the library
   already owns.

## Rules for the report

- Only findings you checked against the code; each with `path:line`, what to change, and why.
- Most valuable first. No style nits (formatting, naming taste) unless the repository's written rules ask for them.
- A simplification that changes behaviour is not a simplification: say so or drop it.
- If nothing is found, say which files and lenses were checked.
