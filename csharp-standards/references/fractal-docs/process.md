<!-- GENERATED from fractal-docs 1.0.0 by scripts/sync_fractal_docs.py. Do not edit here. -->

# Fractal Document Set — process, templates and review loop

Every unit of work — project, module, feature, task — is a *node*. Every node carries the same
five documents. A task is a small project; a project is a large task. Only the depth changes.

## When a node is created, where, and at which level

- A node is created for every request that plans or changes production code, in any language —
  any code committed to a repository or delivered to run (scripts, tests, infrastructure-as-code,
  SQL and config-as-code included). A pure code review, a question, a snippet shown in chat or a
  throwaway scratch experiment creates no node.
- Level — the smallest that fits: one PR with one goal is a **task**; several PRs in
  one area are a **feature**; several features behind their own interfaces are a **module**;
  work that spans modules is a **project**.
- A request with no existing parent node gets `Parent: user request` (quote the request). A
  parentless task lives at `docs/tasks/<slug>/task.md`; a bigger parentless node at
  `docs/<slug>/`.
- A later change to a done node is a new child task of that node; if the done node is a task,
  the new task goes under the done task's parent (a parentless done task: a new parentless task
  that cites it). If the change adds or changes a REQ, first amend the done node's PRD (the
  change rules re-open its review), then create the child that fulfils the new REQ.

## The five documents

| # | Document | Answers | Written by | Derived from |
|---|---|---|---|---|
| 1 | PRD | What and why? | Architect | parent PRD (top node: the user's request or brief) |
| 2 | Design | How? | Architect | PRD |
| 3 | Acceptance | When is it done, successfully? | Architect | PRD |
| 4 | Test plan | How do we prove each AC? | Counter model | Acceptance |
| 5 | Blind review | What is wrong with 1–4? | Blind reviewer | 1–4 only |

Acceptance derives from the PRD, not from the design, so a wrong design cannot redefine "done".
The Architect clarifies the top node's PRD with the user *before* the first review; inside the
rework loop the user is reached only through an escalation.

## Order and decomposition

1. Write documents 1–4 of the node.
2. Run the blind review until PASS (see "Rework loop").
3. Only after PASS: if the design splits the node, the Architect creates the child nodes from the
   design and each child runs this same sequence. Anything a child depends on (shared
   contracts, wiring or configuration it needs) is itself a child node; composing the finished
   children is parent scope.
4. A node with no children is implemented directly. A parent, once all its children are done,
   implements its own remaining scope — the REQs it fulfils itself and its own test-plan rows
   (integration, e2e, manual) — and is then validated.

Children never start while their parent's blind review is not PASS.

## Layout

Project, module and feature nodes: five files. Task nodes: one `task.md` with five sections.

    docs/<project>/
    ├─ prd.md  design.md  acceptance.md  test-plan.md  blind-review.md
    └─ <module>/
       ├─ prd.md  design.md  acceptance.md  test-plan.md  blind-review.md
       └─ <feature>/
          ├─ prd.md  design.md  acceptance.md  test-plan.md  blind-review.md
          └─ <task>/
             └─ task.md          (sections: PRD · Design · Acceptance · Test plan · Blind review)

A small project may skip intermediate levels (e.g. project → tasks directly). Node folder names
are kebab-case slugs.

## Depth by level

| Level | PRD | Design | Acceptance | Test plan |
|---|---|---|---|---|
| Project | goals, users, scope, non-goals, constraints, success metrics | HLD: components, boundaries, data flow, external dependencies, split into modules | release gates, verifiable before release | strategy (levels, environments, gates) + its own e2e/manual rows |
| Module | responsibilities, contracts with other modules | layer placement per the language standards skill (e.g. Manager/Engine/Accessor) or the project's existing structure, interfaces, data contracts, split into features | contract-level behaviour | strategy + integration rows |
| Feature | behaviour / user story | call sequence, data contracts, error and cancellation paths, split into tasks | Given/When/Then per behaviour | unit + integration rows |
| Task | 3–5 lines | files, classes or functions touched | 1–5 ACs | per AC: happy path, validation and edge rows |

Every AC must be verifiable before the node is declared done. Outcomes that can only be measured
after release (adoption, revenue, usage) are PRD *success metrics*, not ACs.

## Traceability IDs

Format: `<NODE>-<TYPE>-<n>`, NODE = short uppercase slug, e.g. `ORD-SUBMIT-AC-3`.

- Every REQ has ≥1 DES and ≥1 AC; every DES and AC cites ≥1 REQ.
- Every AC has ≥1 TP row; every TP row cites ≥1 AC.
- A child PRD lists the parent REQ IDs it fulfils. Every parent REQ is fulfilled by a child or
  by the parent itself.
- Tests carry their TP ID in a tag the test framework supports, or in the test name — e.g. xUnit
  `[Trait("TP", "ORD-SUBMIT-TP-4")]`, NUnit `[Property("TP", …)]`, MSTest `[TestProperty("TP", …)]`,
  pytest `@pytest.mark.tp("ORD-SUBMIT-TP-4")` (register the `tp` marker), Jest/Vitest a
  `[ORD-SUBMIT-TP-4]` name prefix.
- Test-plan Kind: `unit` / `integration` / `e2e` / `manual`. A `manual` row names the evidence it
  records (screenshot, log, signed checklist).

## Templates — project, module, feature

### prd.md

    # <Node> — PRD
    Parent: <parent node, or "user request: <quote>"> · Fulfils: <parent REQ IDs>
    ## Problem / goal
    ## Scope
    ## Non-goals
    ## Requirements
    | ID | Requirement | Priority (Must / Should / Could) |
    ## Success metrics (measured after release — not ACs)
    ## Constraints & assumptions
    ## Open questions

### design.md

    # <Node> — Design
    ## Overview
    ## Decisions
    | ID | Decision | Satisfies (REQ) | Alternatives rejected — why |
    ## Layer placement (per the language standards skill, e.g. Manager / Engine / Accessor, or the project's existing structure)
    ## Data contracts
    ## Error and cancellation paths
    ## Child nodes (if any) — name and the REQ IDs each fulfils
    ## Risks

### acceptance.md

    # <Node> — Acceptance criteria
    | ID | Criterion (Given / When / Then — measurable, verifiable before done) | Covers (REQ) |
    ## Definition of done
    Blind review PASS · all ACs pass · all child nodes done · no `stale` document.

### test-plan.md

    # <Node> — Test plan
    ## Strategy (project and module only): test levels, environments, gates
    ## Cases
    | ID | AC | Behaviour | Case (happy / validation / edge / cancellation) | Kind (unit / integration / e2e / manual) | Test name or evidence |

### blind-review.md

    # <Node> — Blind review
    ## Reviews
    | Review | Date | Reviewer (agent / model) | Mode (BLIND / NOT BLIND) | Inputs seen | Verdict (PASS / BLOCKED) |
    ## Findings
    | ID | Raised in | Severity | Target (doc + ID) | Finding | Status | Reworks (NEW / total) | Resolution log | Reviewer note |
    ## Notes (pass-A findings not opened because they restate a settled finding)

## Template — task

### task.md

    # <Task> — Task
    Parent: <parent node, or "user request: <quote>"> · Fulfils: <parent REQ IDs>

    ## 1. PRD
    <3–5 lines: goal, scope, non-goals>
    | ID | Requirement | Priority (Must / Should / Could) |
    Assumptions:

    ## 2. Design
    | ID | Decision | Satisfies (REQ) |
    Files / classes / functions touched:

    ## 3. Acceptance
    | ID | Criterion (Given / When / Then — measurable) | Covers (REQ) |

    ## 4. Test plan
    | ID | AC | Behaviour | Case | Kind | Test name or evidence |

    ## 5. Blind review
    Reviews:
    | Review | Date | Reviewer (agent / model) | Mode | Inputs seen | Verdict |

    Findings:
    | ID | Raised in | Severity | Target (section + ID) | Finding | Status | Reworks (NEW / total) | Resolution log | Reviewer note |

    Notes:

## Blind review

### Who

The blind reviewer is none of the Architect, the counter model or the implementor. Every review
uses a fresh context; prefer a different model from the authors.

Fallback: if the host cannot start a separate agent, the same agent runs passes A and B with the
standard inputs below (in a fresh sub-context if possible), records Mode `NOT BLIND`, tells the
user, and states in any escalation that NEW vs REPEAT was self-judged.

### Inputs

- **Pass A — cold review:** documents 1–4 of the node (for a task: sections 1–4 of `task.md`);
  the parent's PRD and acceptance criteria (top node: the user's request or brief); this skill
  and the standards skills that apply to the design (e.g. `csharp-standards`, `ai-standards`).
  The findings table is not shown in this pass.
- **Pass B — follow-up (from Review 1 on):** the findings table and the diff of documents 1–4
  since the previous review. The only author input it contains is one-line table entries
  (`R<k>: <doc + ID changed>`, `REJECTED: <reason>`).
- **Never:** chat history, author reasoning outside the table, code.

### What to challenge, at minimum

- **Requirements** — missing, ambiguous, contradictory, untestable, scope creep vs the parent.
- **Design** — a REQ with no DES; a violation of an applicable standards rule; a simpler
  alternative.
- **Acceptance** — not measurable; a REQ with no AC; an AC that tests the design instead of the
  requirement; an AC that cannot be verified before the node is done.
- **Test plan** — an AC with no row; missing validation / edge / null / cancellation cases; a
  wrong unit-vs-integration split.

### Severity

- **BLOCKER** — any of: a REQ with no DES or no AC; an AC with no test-plan row; an AC that
  cannot be measured or verified before done; contradictory REQs; a design that violates a hard
  rule of an applicable standards skill; scope beyond the parent's REQs.
- **SHOULD** — a real gap that does not break correctness: a missing edge-case row, ambiguous
  wording, a simpler design worth considering.
- **NIT** — wording, format, naming.

Verdict PASS = no BLOCKER with Status OPEN or ESCALATED.

## Rework loop — no BLOCKER reaches the user with fewer than 3 reworks

Statuses: `OPEN` · `CLOSED` · `ESCALATED` · `WAIVED`. A BLOCKER keeps its ID across reviews.

**Review 0** is the first review. **Round k** = the authors rework documents 1–4, then a fresh
reviewer runs **Review k** (pass A, then pass B).

1. **Rework.** In every round the authors change documents 1–4 to resolve every OPEN BLOCKER —
   a *rework* is always a change to the documents. The Resolution log records only what changed
   (`R<k>: <doc + ID>`). Each SHOULD is fixed or marked `REJECTED: <one-line reason>`.
2. **Judge.** In pass B the reviewer — never the authors — marks each earlier finding CLOSED or
   OPEN, marks each rework NEW (a materially different approach to the finding's cause) or
   REPEAT (same approach, rewording, cosmetic), and writes one Reviewer note line per judged
   rework: `R<k> NEW|REPEAT: <approach seen> — <why still OPEN>`. These lines let later reviewers
   compare approaches and feed the escalation package. An ESCALATED finding stays ESCALATED
   unless the documents now resolve it (then CLOSED).
3. **Settled stays settled.** A pass-A finding that restates or reverses a CLOSED, WAIVED or
   user-decided finding goes under Notes, not into the table — unless it shows a hard-rule
   violation introduced since then; then that finding re-opens, keeps its earlier counts, and is
   escalated no sooner than one rework after it re-opens. Any other restatement of an existing
   finding is merged into its ID.
4. **Escalation trigger, per BLOCKER.** A BLOCKER becomes ESCALATED when it is still OPEN after
   **3 NEW reworks**, or after **5 reworks of any kind** (label `NOT CONVERGING`). Either way it
   has been reworked at least 3 times. Counts start in the round after the BLOCKER was raised.
   An ESCALATED BLOCKER gets no further reworks until the user decides, and is never escalated
   twice for the same counts.
5. **Cut-off.** Review 10 is the last review that runs pass A. From Review 11 on, only pass B
   runs, on the findings already in the table (it can re-open a finding whose rework caused a
   regression). Every OPEN BLOCKER still runs its own rule 4, so the loop always ends and every
   escalated BLOCKER has had at least 3 reworks.
6. **One escalation package per pause.** Rounds continue while any BLOCKER is OPEN. When none is
   OPEN and at least one is ESCALATED, the node pauses and sends **one** escalation package.
   Meanwhile, other nodes that do not depend on this one continue.
7. **Missing information** is not a reason to stop early: record an explicit assumption (PRD
   "Constraints & assumptions", or `Assumptions:` in `task.md`) and continue; list it in the
   escalation if one is needed.
8. **Scope changes are the user's.** Dropping, narrowing or weakening a REQ or AC that traces to
   the user's request or to a parent REQ is never applied to pass the review; it is offered as an
   option in the escalation. Removing scope creep that nothing upstream asked for is a normal fix.

### Escalation package

One per paused node, short, in the user's language, containing exactly:

- **Node** and each ESCALATED BLOCKER: ID, the finding in one line, and `NOT CONVERGING` if so.
- **What was tried** — the reviewer's note lines (`R<k> NEW|REPEAT: <approach> — <why still
  OPEN>`).
- **Decisions needed** — one question per ESCALATED BLOCKER, each with a recommended option and,
  where relevant, the scope-change option from step 8.
- **Assumptions** that need confirming.
- **What is already done** and which other nodes continue meanwhile.

### After the user decides

- Record the decision in the Resolution log: `USER <YYYY-MM-DD>: <decision>`, or
  `WAIVED by user <YYYY-MM-DD>` (Status WAIVED counts as closed).
- The decision is final. The authors apply it, then a fresh review runs. In pass B the reviewer
  only checks that the decision was applied — CLOSED, or OPEN with the note "misapplied" — and
  never re-judges its merits.
- The review after the decision starts a new count: it is treated as Review 0 for the cut-off in
  step 5, and every BLOCKER the decision touched starts its rework counts from zero.

## Change rules (after PASS)

- A change to the meaning of a REQ, DES, AC or TP row after PASS re-opens the blind review: a new
  Review 0 with fresh counts. Filling in evidence, test names, links or statuses does not.
- A PRD change after PASS marks the node's design, acceptance and test plan `stale`, plus every
  child node whose "Fulfils" cites a changed or removed REQ.
- A design change after PASS that changes how the node splits marks the affected child nodes
  `stale`.
- An acceptance change after PASS marks the test plan `stale`.
- Mark `stale` with a first line in the file (or the `task.md` section): `> STALE: <reason>`. The
  author removes it after re-checking; the node still needs a new blind review PASS.
- A `stale` document or a review that is not PASS blocks the node's children and implementation.
