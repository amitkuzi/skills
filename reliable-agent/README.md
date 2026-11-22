# Reliable

A small Agent Skill for resuming project work across sessions. It keeps an existing roadmap authoritative, records verified outcomes, and distinguishes a blocker or an uncertain side effect from completion. It contains no executable code, connector, hooks, or permission grants.

## Install

Manually copy the entire `reliable-agent/` directory from a reviewed checkout into **one** matching skills directory. Preserve the directory name and its `SKILL.md` and `references/` files. If the destination exists, compare the versions before replacing anything; don't overwrite a separate synced or custom skill. Start a fresh session in the target project and confirm that this is the version being discovered.

| Host | Current project | Personal |
|---|---|---|
| Claude Code | `.claude/skills/reliable-agent/` | `~/.claude/skills/reliable-agent/` |
| OpenAI Codex | `.agents/skills/reliable-agent/` | `~/.agents/skills/reliable-agent/` |

For manual invocation in Claude Code, use `/reliable-agent` with a short task description; if a same-named skill is also visible, check [Claude Code skill resolution](https://code.claude.com/docs/en/skills#resolve-skills-that-share-a-name). In Codex, select **reliable-agent** from the skill list or type `$reliable-agent` in clients that support skill mentions. See [Codex skill discovery](https://learn.chatgpt.com/docs/build-skills) and the [official skill install directory table](https://developers.openai.com/api/reference/cli).

Try this in a disposable project: “Use reliable-agent to resume this sample roadmap. Confirm which task is next without contacting anyone.” See the [sample roadmap](references/roadmap.md). Structural and sample checks are not proof that a particular host or model will follow the workflow. To confirm your installation, inspect the skill listing and run a non-consequential sandbox exercise.

The skill inherits host and project permissions. It doesn't lock files on its own, supply approvals, or automatically act on reminders.

[MIT license](LICENSE).
