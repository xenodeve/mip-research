# Anthropic's `code-review` plugin, adapted

`.github/opencode/skills/code-review/SKILL.md` is a modified work of `plugins/code-review/commands/code-review.md` from Anthropic's
Claude Code plugin marketplace (`anthropics/claude-plugins-official`), licensed under the Apache License 2.0 (`LICENSE` here, the
upstream copy). Upstream file as read on 2026-11-28 from the local marketplace copy: sha256
`3f02ea6eed996590348264777b2e324859a6e2c0c5f7dd298617ea21deb3b1b2`.

Changes (2026-11-28, for one OpenCode agent in this repository's pull-request review): the model-specific subagents (haiku, sonnet,
opus) are replaced by passes one agent runs in turn; the pull request is read from the git checkout (`git diff HEAD^1 HEAD`) instead
of `gh`; `CLAUDE.md` compliance reads `AGENTS.md` and `CLAUDE.md`; posting inline comments and the `--comment` flow are removed (the
OpenCode GitHub integration posts the report); the high-signal rules, the false-positive list and the re-check of every issue are
kept in substance.
