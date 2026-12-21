# Changelog

## 1.2.0 — 2026-12-22

- Bundles a generated copy of `fractal-docs` in `references/fractal-docs/`, used when that skill is
  not installed. The skill no longer refuses to write code because `fractal-docs` is missing.

## 1.1.0 — 2026-12-22

- Adopts the language-agnostic [`fractal-docs`](../fractal-docs) skill: every C#/.NET project,
  module, feature and task gets PRD, design, acceptance criteria, test plan and blind review, with
  a passing blind review before any code. (The rules were first drafted inside this skill on
  2026-12-21 and moved to `fractal-docs` before release.)
- Rule 19 now requires the full `fractal-docs` document set, not only a test plan, with no comment
  waiver.
- `counter-model-review.md`: Architect and Blind reviewer roles; per-node loop — documents, blind
  review, decomposition, then implementation; parents implement their own remaining scope after
  their children; checklist extended (documents, blind review PASS, every AC proven by TP ID).
- `testing.md`: test plan per node; every row cites the AC it proves; TP IDs on tests (xUnit,
  NUnit, MSTest); `e2e` and `manual` kinds for project and module acceptance.
- Description and trigger updated; `metadata` version and release date added.

## 1.0.0

- Initial release (release date not recorded): Manager/Engine/Accessor architecture, types,
  async, logging, testing, naming rules and the counter-model review workflow.
