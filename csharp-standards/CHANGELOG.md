# Changelog

## 1.1.0 — 2026-12-21

- New hard-rule section **Fractal document set** (D1–D7): every node — project, module, feature,
  task — carries the same five documents: PRD, design, acceptance criteria, test plan and blind
  review.
- Project, module and feature nodes keep five files; a task node keeps one `task.md` with five
  sections.
- Fixed order PRD → design → acceptance → test plan → blind review → child nodes or code.
  Acceptance derives from the PRD; the test plan derives from acceptance; traceability IDs
  `REQ` / `DES` / `AC` / `TP` / `BR`.
- Blind review by a separate agent (none of the Architect, counter model or implementor) that
  sees only the documents, the parent's PRD and acceptance, the standards and the findings table;
  fresh context every review; `NOT BLIND` fallback when no separate agent is available. Defined
  BLOCKER criteria for document reviews.
- Rework loop: a rework is always a change to the documents; a BLOCKER is escalated to the user
  only after at least 3 reworks (3 NEW reworks judged by the reviewer, or 5 of any kind —
  `NOT CONVERGING`), with reviewer-written notes per rework. Settled findings stay settled; pass A
  runs only up to Review 10, so the loop always ends. One escalation package per paused node; the user's decision is final
  (`USER` / `WAIVED`). Weakening a REQ or AC that traces upstream is never self-approved.
- Children are created only after the parent's blind review passes; parents implement and test
  their own remaining scope after their children are done; a change to the meaning of
  documents 1–4 after PASS re-opens the review.
- Defaults for level choice and for requests with no parent node (`docs/tasks/<slug>/task.md`).
- New reference file `references/fractal-docs.md` (templates, layout, depth by level, rework loop,
  escalation package, change rules).
- `counter-model-review.md`: Architect and Blind reviewer roles, per-node loop with a blind-review
  step before implementation, checklist extended.
- `testing.md`: test plan per node; every row cites the AC it proves; TP IDs on tests (xUnit, NUnit,
  MSTest); `e2e` and `manual` kinds for project and module acceptance.
- Rule 19 now requires the full document set, not only a test plan, with no comment waiver.

## 1.0.0

- Initial release (release date not recorded): Manager/Engine/Accessor architecture, types,
  async, logging, testing, naming rules and the counter-model review workflow.
