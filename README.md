# skills

Amit Kuzi's [Agent Skills](https://agentskills.io) — reusable instruction packages for Claude
(and any other Agent-Skills-compatible platform: Cursor, VS Code, GitHub Copilot, etc.).

Each skill is a self-contained folder with a `SKILL.md`, its own `README.md`, and its own
`LICENSE`.

## Skills

| Skill | What it does | License |
|---|---|---|
| [`adhd-hebrew`](./adhd-hebrew) | Ultra-concise, BLUF-first, scannable Hebrew response formatting for an ADHD reader — plus wrong-keyboard-layout (Hebrew/English) decoding. | MIT © Amit Kuzi |
| [`ai-standards`](./ai-standards) | Testable multi-step AI workflows with Manager/Engine/Adapter boundaries, boundary validation and layered verification, on top of [`fractal-docs`](./fractal-docs). Codex and Claude. | MIT © Amit Kuzi |
| [`bug`](./bug) | Diagnose and fix bugs with a verified Red/Green regression test, for Codex and Claude Code. | MIT © Amit Kuzi |
| [`csharp-standards`](./csharp-standards) | Team C#/.NET coding standards on top of [`fractal-docs`](./fractal-docs) — Manager/Engine/Accessor layering, immutable DTOs, async/`CancellationToken` rules, structured logging, test-plan-first workflow. | MIT © Amit Kuzi |
| [`export`](./export) | Packages agent instructions and explicitly selected data separately; verifies manifests and restores to an inert review workspace. | MIT c Amit Kuzi |
| [`draft`](./draft) | Draft · ניסוח. Plans, writes and revises posts, articles and documents with a PRD, HLD, outline and a scored review above 90. | MIT © Amit Kuzi |
| [`first-contact-review`](./first-contact-review) | Reviews a draft Hebrew first-contact B2B email or contact-form message before sending: 0-100 score, quoted findings, corrected draft, Israeli anti-spam checks. Claude and Codex. | MIT © Amit Kuzi |
| [`fractal-docs`](./fractal-docs) | Language-agnostic development process: every project, module, feature and task gets PRD, design, acceptance criteria, test plan and blind review before code; a failing review is reworked at least 3 times before it is escalated. Codex and Claude. | MIT © Amit Kuzi |
| [`grill-me`](./grill-me) | Relentless, structured interview that stress-tests a plan or decision before you act on it. **Sourced from [mattpocock/skills](https://github.com/mattpocock/skills)**, used unmodified. | MIT © Matt Pocock |
| [`linkedin-post-review`](./linkedin-post-review) | Reviews a LinkedIn post draft before publishing — scored critique, blockers, top 3 fixes as quote → replacement, three alternative hooks; data-backed rubric, stdlib checker script, Hebrew/RTL aware. Codex and Claude. | MIT © Amit Kuzi |
| [`loaded-monitor`](./loaded-monitor) | Claude Code mod: panel listing loaded plugins, skills, tools and MCP servers with status and a per-item menu (in progress). | MIT © Amit Kuzi |
| [`prompt-score`](./prompt-score) | Scores every prompt 1-100 for prompt-engineering quality, with an actions menu (breakdown, tips, rewrite, history). Claude Code mod plus a Codex skill. | MIT © Amit Kuzi |
| [`refactor`](./refactor) | Behavior-preserving refactoring: Clean Code + SOLID on every function, public functions as story-like orchestrations, pure engines split from I/O accessors, duplication unified. | MIT © Amit Kuzi |
| [`report`](./report) | Produces a structured, sourced Hebrew report (status / research / decision / post-mortem / periodic) from connected tools and the web. | MIT © Amit Kuzi |
| [`reliable-agent`](./reliable-agent) | Maintains a project roadmap across sessions and records outcomes only when verified. | MIT © Amit Kuzi |
| [`slant3d`](./slant3d) | Audits and adapts CAD/mesh models for repeatable production FDM, with explicit approval gates, assembly checks, orientation proposals, and local FreeCAD/Blender analysis. | MIT © Amit Kuzi |
| [`stage-gate`](./stage-gate) | Mandatory end-of-stage checkpoint for multi-stage dev missions — refactor pass, adversary + usability review, score-and-fix loop to >90, iteration log, live demo, hard stop for human approval before the next stage. | MIT © Amit Kuzi |
| [`visual-manual`](./visual-manual) | Branded LEGO/IKEA-style assembly and installation manuals: Hebrew right, English left, HTML and PDF by default, with inline SVG diagrams. | MIT © Amit Kuzi |

## Install

Every skill folder works the same way. `csharp-standards` and `ai-standards` bundle a
copy of `fractal-docs`, so each also works alone. Edit only `fractal-docs/`, then run
`python scripts/sync_fractal_docs.py`; CI fails if a copy is out of date.

**Claude.ai** — zip the skill's folder, then **Settings → Features → Skills → + → Create skill**
and upload the ZIP.

**Claude Code**
```bash
git clone https://github.com/amitkuzi/skills.git /tmp/skills
cp -r /tmp/skills/<skill-name> ~/.claude/skills/<skill-name>
```

**Claude API**
```python
import anthropic
client = anthropic.Anthropic(api_key="your-api-key")
with open("<skill-name>.skill", "rb") as f:
    skill = client.skills.create(name="<skill-name>", file=f)
```

See each skill's own `README.md` for a usage example and any skill-specific notes.

`slant3d` generates separate Claude Code and Codex packages. Follow its
[platform-specific installation instructions](./slant3d/README.md#install) instead of copying the
source folder directly.

## Structure

```
skills/
  adhd-hebrew/         SKILL.md, README.md, LICENSE
  ai-standards/          SKILL.md, CHANGELOG.md, LICENSE, references/fractal-docs/
  csharp-standards/     SKILL.md, README.md, CHANGELOG.md, LICENSE, references/*.md
  draft/                 SKILL.md, README.md, LICENSE, agents/, references/
  first-contact-review/  SKILL.md, README.md, CHANGELOG.md, LICENSE, agents/openai.yaml
  fractal-docs/          SKILL.md, README.md, CHANGELOG.md, LICENSE, agents/openai.yaml, references/process.md
  grill-me/              SKILL.md, README.md, LICENSE
  linkedin-post-review/  SKILL.md, README.md, LICENSE, agents/, references/*.md, scripts/
  refactor/              SKILL.md, README.md, LICENSE, references/*.md
  report/                SKILL.md, README.md, LICENSE
  reliable-agent/     SKILL.md, README.md, LICENSE, references/
  slant3d/               SKILL.md, README.md, LICENSE, agents/, docs/, references/, scripts/
  stage-gate/            SKILL.md, README.md, LICENSE
  visual-manual/         SKILL.md, README.md, LICENSE, agents/, assets/
```

## License

Each skill carries its own `LICENSE`. All are MIT; `grill-me` credits its original author
(Matt Pocock) rather than Amit Kuzi, since it's redistributed unmodified.
