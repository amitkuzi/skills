# csharp-standards

An [Agent Skill](https://agentskills.io) that enforces Amit Kuzi's team coding standards for
C#/.NET work, on top of the language-agnostic `fractal-docs` process: the
Manager/Engine/Accessor three-layer architecture, immutable DTOs, async and `CancellationToken`
rules, structured logging, and a test-plan-first workflow.

**Version:** 1.2.0 — **Released:** 2026-12-22 (canonical source: `metadata` in `SKILL.md`). See [CHANGELOG.md](./CHANGELOG.md).

Works with Claude (claude.ai, Claude Code, Claude API) and any other agent platform that supports
the open Agent Skills standard.

## What it does

Applies a fixed, binary rule set to any C#/.NET task — writing, refactoring, reviewing, or
planning code, adding a service or interface, touching data access, or producing a test plan —
even when the user doesn't mention "standards" or "architecture" explicitly:

- **Fractal document set** — every C#/.NET project, module, feature and task follows the
  language-agnostic [`fractal-docs`](../fractal-docs) skill: PRD, design, acceptance criteria, test
  plan and blind review, with a passing blind review before any code. This skill's rules shape the
  design, and the blind review checks the design against them. A copy is bundled, so
  this skill also works when installed alone.
- **Architecture** — hard layer direction `API -> Manager -> Engine`, `Manager -> Accessor`;
  Engines never touch Accessors; Accessors return DTOs, never storage entities.
- **Types** — `record`/`record struct` for DTOs and results; immutable data across layer
  boundaries; nullable reference types on, no unexplained `!`.
- **Async & performance** — no `.Result`/`.Wait()`/`async void`; every public async method takes
  and forwards a `CancellationToken`; no N+1, no unbounded materialization.
- **Logging, config, security** — `ILogger<T>` only, structured logging, no PII, no secrets in
  code or `appsettings.*`.
- **Testing** — every new public method on an injected service gets tests; a written test plan,
  derived from the acceptance criteria, precedes implementation (see the `fractal-docs` skill
  and `references/testing.md`).
- **Naming & docs** — consistent acronym casing, "why"-not-"what" doc comments.

When a rule can't be followed, the skill adds an inline comment explaining why, rather than
silently skipping it — except rule 19 and the `fractal-docs` rules, which cannot be waived.

## Reference files

These files under `references/` are loaded on demand, not on every run:

| File | Read it when |
|---|---|
| `architecture.md` | designing or reviewing layer placement, DTO boundaries, DI wiring |
| `testing.md` | writing a test plan, choosing unit vs integration, naming tests |
| `async-and-performance.md` | async chains, cancellation, streaming, hot paths |
| `logging-and-errors.md` | exception policy, log levels, structured event design |
| `fractal-docs/rules.md`, `fractal-docs/process.md` | planning or changing code when the `fractal-docs` skill is not installed (generated copy) |
| `counter-model-review.md` | every node: how the `fractal-docs` flow runs here, the competing-model code review and the checklist |

## Install

Works on its own: a copy of [`fractal-docs`](../fractal-docs) is bundled. Install `fractal-docs`
as well to cover code in other languages; when present, it is used instead of the copy.

### Claude.ai (Pro / Max / Team / Enterprise)
1. Download or clone this repo, zip the `csharp-standards/` folder (including `references/`).
2. **Settings → Features → Skills** (or **Customize → Skills**) → **+** → **Create skill** →
   upload the ZIP.

### Claude Code
```bash
git clone https://github.com/amitkuzi/skills.git /tmp/skills
cp -r /tmp/skills/csharp-standards ~/.claude/skills/csharp-standards
```

### Claude API
```python
import anthropic
client = anthropic.Anthropic(api_key="your-api-key")
with open("csharp-standards.skill", "rb") as f:
    skill = client.skills.create(name="csharp-standards", file=f)
```

## Example

**Prompt:** "Add an endpoint that lets a user cancel a subscription."

**What changes in the response:** the agent routes the change through
`SubscriptionsManager` (never straight from the API to the Accessor), has the Manager load state
via the Accessor, validate it, hand it to the Engine, then persist through the Accessor; the new
method takes a `CancellationToken` and forwards it; the DTO crossing the boundary is a `record`;
and a `task.md` (PRD, design, acceptance, test plan, blind review) is written and passes its
blind review before the implementation.

## License

MIT — see [LICENSE](./LICENSE).
