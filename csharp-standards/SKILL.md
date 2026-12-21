---
name: csharp-standards
description: Team coding standards for .NET/C# work — the fractal per-level document set (PRD, design, acceptance criteria, test plan, blind review) required for every project, module, feature and task, the Manager/Engine/Accessor three-layer architecture, immutable records and DTOs, async and CancellationToken rules, structured logging, testing requirements, and the counter-model review workflow. Use this skill for ANY task that plans, writes, refactors, reviews, or tests C#/.NET code, starts a C#/.NET project, module, feature or task, adds a service or interface, touches data access, or produces a test plan — even when the user does not mention standards, architecture, documents, or conventions explicitly.
metadata:
  version: "1.1.0"
  released: "2026-12-21"
---

# C# / .NET Coding Standards

Apply these rules to all C#/.NET work. They are binary — either the work complies or it does not.
When a numbered code rule (1–21, except 19) cannot be followed, do not silently skip it: add an inline
comment stating exactly why. The D rules have no comment waiver; their only exceptions are the
`NOT BLIND` fallback (D5) and escalation to the user (D6).

## Fractal document set (hard rules)

Every unit of work is a *node*: project → module → feature → task. Every node carries the same
five documents; only their depth changes with the level, never the set.
Templates, layout and the review loop: `references/fractal-docs.md`.

D1. Every request that plans or changes production C#/.NET code is a node; the smallest is a
    task. Every node has five documents: PRD, Design, Acceptance, Test plan, Blind review.
    Project, module and feature nodes keep them as five files (`prd.md`, `design.md`,
    `acceptance.md`, `test-plan.md`, `blind-review.md`); a task keeps them as five sections of
    one `task.md`. A pure code review or a question creates no node.
D2. Fixed order: PRD → Design → Acceptance → Test plan → Blind review → child nodes or code.
    No child node and no production code until the node's blind review verdict is PASS.
D3. Acceptance derives from the PRD, not from the design. The test plan derives from acceptance.
D4. Traceability: every item has an ID (`REQ` / `DES` / `AC` / `TP` / `BR`). Every REQ has a
    DES and an AC, and every AC a TP row — and each cites what it covers; a child PRD cites the
    parent REQs it fulfils.
D5. The blind reviewer is none of the Architect, the counter model or the implementor; it gets a
    fresh context for every review (prefer a different model) and sees only the inputs listed in
    `references/fractal-docs.md` (the node's documents, the parent's PRD and acceptance, the
    standards; from Review 1 the findings table and the diff) — never chat, author reasoning or
    code. If no separate agent can be started, the same agent runs the review with those inputs,
    labels it `NOT BLIND`, and tells the user.
D6. A BLOCKED review is reworked autonomously; a rework is always a change to the documents. A
    BLOCKER is escalated to the user only after at least 3 reworks: 3 NEW reworks judged by the
    reviewer, or 5 reworks of any kind (`NOT CONVERGING`). A node sends one escalation package
    when it pauses, and the user's decision is final. Dropping or weakening a REQ or AC that
    traces to the user's request or a parent REQ is never self-approved — it is offered in the
    escalation. Loop details: `references/fractal-docs.md`.
D7. A node is done only when its blind review is PASS, all its ACs pass, all its children are
    done, and no document is `stale`. A change to the meaning of documents 1–4 after PASS
    re-opens the blind review.

## Architecture (hard rules)

1. Dependency direction: `API -> Manager -> Engine` and `Manager -> Accessor`.
   Never skip a layer, never reverse a dependency.
2. **Engine never references an Accessor.** Engines are pure domain logic over data handed to them.
3. Standard Manager flow:
   a. call the Accessor(s) to load the data/state the operation needs
   b. validate that data/state
   c. pass it to the Engine for processing
   d. persist the resulting state through the Accessor
   If this flow is not feasible for a given method, add a comment explaining exactly why.
4. Accessors return DTOs. Storage entities never cross the Accessor boundary.
5. Utils and extension methods are for readability only — never for business logic or state.

## Types and data

6. Prefer `record` / `record struct` for DTOs, results, options, and messages.
7. Data structures crossing a layer boundary are immutable: init-only or constructor-set, no public setters, no mutable collection properties (expose `IReadOnlyList<T>` / `IReadOnlyDictionary<,>`).
8. Nullable reference types enabled. No `!` (null-forgiving) without an inline justification comment.

## Async and performance

9. No `.Result`, no `.Wait()`, no `async void` (event handlers excepted).
10. Every public async method accepts a `CancellationToken` and passes it down the whole chain.
11. No N+1 access patterns; no unbounded materialization of large sets — stream or page.

## Logging, config, security

12. Inject `ILogger<T>` (or the platform-appropriate logging abstraction). Never `Console.WriteLine`, never a static logger.
13. Structured logging only — message templates with named properties, not string interpolation.
14. No PII in log messages or log properties.
15. No secrets or connection strings in code or `appsettings.*` — configuration provider only.

## Testing

16. Every new public method on an injected service/interface gets tests.
17. Every major change updates the affected tests and adds new ones. All tests pass before a PR.
18. Unit tests mock only interfaces we own. Anything crossing DB/HTTP/filesystem is an integration test.
19. Each node gets its full fractal document set (D1–D7) before implementation; its test plan is
    derived from its acceptance criteria (see `references/fractal-docs.md` and `references/testing.md`).
    Like the D rules, rule 19 has no comment waiver.

## Naming and docs

20. Human-readable names. Acronyms capitalized consistently across the whole solution (pick `Id`/`Api`/`Db` style and never mix).
21. Public types and members are documented; the comment says *why*, not *what*.

## Reference files

Read the relevant file when the task goes deeper than the rules above:

| File | Read it when |
|---|---|
| `references/fractal-docs.md` | starting any project, module, feature or task; writing a PRD, design, acceptance criteria, test plan or blind review; a blind review fails |
| `references/architecture.md` | designing or reviewing layer placement, DTO boundaries, DI wiring |
| `references/testing.md` | writing a test plan, choosing unit vs integration, naming tests |
| `references/async-and-performance.md` | async chains, cancellation, streaming, hot paths |
| `references/logging-and-errors.md` | exception policy, log levels, structured event design |
| `references/counter-model-review.md` | every node: document set + competing-model review loop |
