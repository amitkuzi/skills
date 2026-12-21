# Changelog

## 0.3.0 — 2026-12-22

- Bundles a generated copy of `fractal-docs` in `references/fractal-docs/`, used when that skill is
  not installed. The skill no longer refuses to write code because `fractal-docs` is missing.

## 0.2.0 — 2026-12-22

- Every AI workflow that is designed or changed now follows the language-agnostic
  [`fractal-docs`](../fractal-docs) skill: PRD, design, acceptance criteria, test plan and blind
  review, with a passing blind review before any code. Step 1's contract and acceptance cases live
  in those documents; the Manager / Engine / Adapter steps are the design's layer placement.
- Description updated to name the `fractal-docs` dependency.

## 0.1.0 — 2026-11-29

- First release: Manager / Engine / Adapter boundaries for testable multi-step AI workflows,
  boundary validation, layered verification and the service-request routing example.
