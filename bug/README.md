# bug

Version: 0.1.0. Release date: 2026-12-01.

Diagnose a software defect, prove it with a failing regression test, fix the cause, and verify the same test passes. The Red/Green gate follows [Simon Willison's Red/Green TDD](https://simonwillison.net/guides/agentic-engineering-patterns/red-green-tdd/); static analysis and bounded model escalation are this skill's additions.

| Host | Put this folder in the target repo | Invoke |
| --- | --- | --- |
| Codex | `.agents/skills/bug/` | `$bug Fix issue #123` |
| Claude Code | `.claude/skills/bug/` | `/bug Fix issue #123` |

Both hosts read the same `SKILL.md`. Also works by asking to debug a symptom or inspect a specific area. A stronger model is optional infrastructure, not a dependency, and no provider or model is hardcoded.

See [the sandbox evaluation](eval/README.md) for a repeatable example and observed results.