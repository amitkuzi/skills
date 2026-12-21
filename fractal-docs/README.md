# fractal-docs

Version **1.0.0** · released **2026-12-22** · MIT © Amit Kuzi

An [Agent Skill](https://agentskills.io) that gives every piece of code work — in any language —
the same five documents, at every level: project → module → feature → task. It works in Claude
Code, claude.ai and OpenAI Codex, and in any other host that supports the open Agent Skills
standard. It contains no scripts, hooks, connectors or permission grants.

The version and release date live in the `metadata` block of `SKILL.md`; this README and
`CHANGELOG.md` mirror them.

## What it does

- **Same five documents at every level:** PRD, design, acceptance criteria, test plan and blind
  review. Project, module and feature nodes keep five files; a task keeps one `task.md` with five
  sections.
- **Fixed order:** PRD → design → acceptance → test plan → blind review → child nodes or code.
  Acceptance derives from the PRD (so a wrong design cannot redefine "done"); the test plan
  derives from acceptance; every item is traceable by ID (`REQ` / `DES` / `AC` / `TP` / `BR`).
- **Blind review before code:** a separate agent that never sees the authors' reasoning
  challenges requirements, design, acceptance and test plan.
- **At least 3 reworks before escalating:** a blocking finding reaches the user only after the
  documents were reworked at least 3 times, in one escalation package per node, with a
  recommended option for each decision.
- **Works with language standards:** skills such as `csharp-standards` and `ai-standards` add
  their own rules; the blind review checks the design against them.

## Files

| File | Contents |
|---|---|
| `SKILL.md` | hard rules D1–D7, roles, flow per node |
| `references/process.md` | node levels and placement, templates (including `task.md`), traceability, blind review inputs and severity, rework loop, escalation package, change rules |
| `agents/openai.yaml` | Codex display metadata |

## Install

**Claude.ai** — zip this folder, then **Settings → Features → Skills → + → Create skill** and
upload the ZIP.

**Claude Code**
```bash
git clone https://github.com/amitkuzi/skills.git /tmp/skills
cp -r /tmp/skills/fractal-docs ~/.claude/skills/fractal-docs
```

**Codex** — copy this folder to `.agents/skills/fractal-docs/` (or under your home directory for a
user-wide install) and invoke it with `$fractal-docs`.

## License

MIT — see [LICENSE](./LICENSE).
