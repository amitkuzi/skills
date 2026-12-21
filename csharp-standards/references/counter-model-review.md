# Counter-Model Workflow

The implementing agent does not grade its own work. Every node (see the `fractal-docs` skill) runs
through a blind review of its documents before any code, and through a competing agent (the
"counter model") for test authoring and code review.

## Roles

| Role | Responsibility |
|---|---|
| Architect | writes the node's PRD, design and acceptance criteria; decomposes the node into child nodes after its blind review passes |
| Implementor | writes the production code |
| Counter model | writes the test plan and the tests, reviews the code adversarially |
| Blind reviewer | challenges PRD, design, acceptance and test plan; must be none of the Architect, the counter model or the implementor, with a fresh context every review |
| Validator | confirms the standards checklist before the deliverable ships |

The counter model should be a different model or a separately-prompted agent with no access to the
implementor's reasoning — only to the documents and the resulting code. The blind reviewer's
inputs are listed in the `fractal-docs` skill (`references/process.md` → "Blind review" → "Inputs").

## Loop, per node

1. **Documents** — the Architect writes PRD → design → acceptance. The counter model writes the
   test plan from the acceptance criteria *before* implementation — never from the
   implementation. (Task nodes: these are sections of one `task.md`.)
2. **Blind review** — Review 0, then the rework loop of the `fractal-docs` skill until PASS. A BLOCKER
   is escalated to the user only after it has been reworked at least 3 times. No child node and
   no code until PASS.
3. **Decompose** — if the design splits the node, the Architect creates the child nodes and each
   runs this loop from step 1. When all children are done, the parent continues to step 4 for
   its own scope (the REQs it fulfils itself, its own test-plan rows, composing the finished
   children). A node with no children continues to step 4 directly.
4. **Implement** — the implementor writes production code to satisfy the PRD and the design.
5. **Test implementation** — the counter model implements the planned tests, tagged with their
   TP IDs.
6. **Adversarial code review** — the counter model reviews the diff against this standards set and
   reports findings as: `[BLOCKER] / [SHOULD] / [NIT]`, each with file, line, and rule number
   from `SKILL.md`.
7. **Iterate** — the implementor resolves every `[BLOCKER]`, and either fixes or explicitly
   rejects each `[SHOULD]` with a reason. Repeat 5–6 until no blockers remain. If a fix changes
   the meaning of documents 1–4, edit them and re-run step 2 first.
8. **Validate** — the Validator runs the checklist below, confirms every AC passes, and only then
   does the output move on.

Search or research done inside a node (it creates no node of its own) is double-checked the same
way: the counter model re-runs the search independently and reconciles differences before
findings are accepted.

## Review checklist

- [ ] All five fractal documents exist for the node (files, or `task.md` sections); none `stale`
- [ ] Blind review verdict PASS (any WAIVED BLOCKER recorded with the user's decision and date)
- [ ] Every AC has ≥1 passing test or recorded evidence, traceable by TP ID
- [ ] Dependency direction respected; Engine does not touch an Accessor
- [ ] Manager follows collect -> validate -> process -> persist, or documents the deviation
- [ ] No storage entity crosses the Accessor boundary
- [ ] Cross-boundary types are immutable records
- [ ] No `.Result` / `.Wait()` / `async void`; `CancellationToken` threaded through
- [ ] `ILogger<T>` injected; structured logging; no PII; no secrets
- [ ] Nullable enabled; every `!` justified inline
- [ ] Tests exist for every new public method on an injected interface
- [ ] Unit tests mock only interfaces we own
- [ ] All tests pass; coverage did not decrease
