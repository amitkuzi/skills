# Changelog

## 1.0.0 — 2026-12-22

- First release. Language-agnostic version of the fractal document set first drafted inside
  `csharp-standards` (unreleased 1.1.0 on `development`), moved here so it applies to all code
  writing.
- Hard rules D1–D7: five documents per node (files above task level, one `task.md` per task),
  fixed order, acceptance derived from the PRD, traceability IDs, blind review by a separate
  agent with a `NOT BLIND` fallback, at least 3 reworks before a BLOCKER is escalated, done
  criteria and re-review after changes.
- `references/process.md`: node levels and placement, templates, blind-review inputs and
  severity, rework loop with reviewer-judged NEW / REPEAT reworks, cut-off after Review 10, one
  escalation package per paused node, final user decisions, change rules.
- Roles and flow per node; works on top of language standards skills such as
  `csharp-standards` and `ai-standards`.
- Codex metadata in `agents/openai.yaml`.
