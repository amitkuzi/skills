---
name: fractal-docs
description: Language-agnostic development process — every project, module, feature and task that plans or changes production code, in any language, gets the same five documents (PRD, design, acceptance criteria, test plan, blind review) and passes a blind review before any code; a failing review is reworked at least 3 times before it is escalated to the user. Use for ANY task that plans, writes or changes production code (anything committed to a repository or delivered to run), starts a software project, module, feature or task, or asks for a PRD, design, acceptance criteria or test plan for code — even when the user does not mention documents. Not for pure code reviews, questions or snippets shown in chat.
license: MIT
metadata:
  version: "1.0.0"
  released: "2026-12-22"
---

# Fractal Document Set

Every unit of work is a *node*: project → module → feature → task. Every node carries the same
five documents; only their depth changes with the level, never the set. A task is a small
project; a project is a large task.

This skill is the process. Language and domain standards skills (e.g. `csharp-standards`,
`ai-standards`) add their own rules on top: they shape the design and the code, and the blind
review checks the design against them.

Process details, templates and the review loop: `references/process.md`.

## Hard rules

These rules cannot be waived. Their only exceptions are the `NOT BLIND` fallback (D5) and
escalation to the user (D6).

D1. Every request that plans or changes production code, in any language, is a node; the
    smallest is a task. Every node has five documents: PRD, Design, Acceptance, Test plan, Blind
    review. Project, module and feature nodes keep them as five files (`prd.md`, `design.md`,
    `acceptance.md`, `test-plan.md`, `blind-review.md`); a task keeps them as five sections of
    one `task.md`. Production code = any code committed to a repository or delivered to run,
    including scripts, tests, infrastructure-as-code, SQL and config-as-code. A pure code review,
    a question, a snippet shown in chat or a throwaway scratch experiment creates no node.
D2. Fixed order: PRD → Design → Acceptance → Test plan → Blind review → child nodes or code.
    No child node and no production code until the node's blind review verdict is PASS.
D3. Acceptance derives from the PRD, not from the design. The test plan derives from acceptance.
D4. Traceability: every item has an ID (`REQ` / `DES` / `AC` / `TP` / `BR`). Every REQ has a
    DES and an AC, and every AC a TP row — and each cites what it covers; a child PRD cites the
    parent REQs it fulfils.
D5. The blind reviewer is none of the Architect, the counter model or the implementor; it gets a
    fresh context for every review (prefer a different model) and sees only the inputs listed in
    `references/process.md` (the node's documents, the parent's PRD and acceptance, the
    applicable standards; from Review 1 the findings table and the diff) — never chat, author
    reasoning or code. If no separate agent can be started, the same agent runs the review with
    those inputs, labels it `NOT BLIND`, and tells the user.
D6. A BLOCKED review is reworked autonomously; a rework is always a change to the documents. A
    BLOCKER is escalated to the user only after at least 3 reworks: 3 NEW reworks judged by the
    reviewer, or 5 reworks of any kind (`NOT CONVERGING`). A node sends one escalation package
    when it pauses, and the user's decision is final. Dropping or weakening a REQ or AC that
    traces to the user's request or a parent REQ is never self-approved — it is offered in the
    escalation.
D7. A node is done only when its blind review is PASS, all its ACs pass, all its children are
    done, and no document is `stale`. A change to the meaning of documents 1–4 after PASS
    re-opens the blind review.

## Roles

| Role | Writes |
|---|---|
| Architect | PRD, design, acceptance; creates child nodes after PASS |
| Counter model | test plan (from acceptance, before code), then the tests |
| Blind reviewer | blind review — challenges documents 1–4 |
| Implementor | production code |
| Validator | confirms every AC passes and the applicable standards checklists before the work ships |

The counter model should be a different model or a separately prompted agent from the
implementor. When a standards skill defines its own review workflow (e.g. the counter-model code
review in `csharp-standards`), run it after the code is written.

## Workflow skills that change code

Skills such as `bug` and `refactor` run inside a task node: their diagnosis or characterization
feeds the PRD, a failing (Red) test is a test-plan row, and their fix or refactor steps run only
after the blind review passes.

## Flow per node

1. Architect writes PRD → design → acceptance; counter model writes the test plan.
2. Blind review until PASS, using the rework loop in `references/process.md`.
3. If the design splits the node: create the child nodes, each runs this flow; when they are
   done, the parent implements and tests its own remaining scope.
4. Otherwise: implement, implement the planned tests (each tagged with its TP ID), run the
   standards' code review.
5. Validate against D7 and the acceptance criteria.
