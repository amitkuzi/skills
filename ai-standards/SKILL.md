---
name: ai-standards
description: Design, implement, or review testable multi-step AI workflows using Manager, Engine, and Adapter boundaries. Use for agent orchestration, structured decisions, local or hosted model integration, MCP, ontology-backed decisions, and layered testing. Every workflow change follows the fractal-docs skill (PRD, design, acceptance, test plan and blind review before code). Not for isolated prompt wording changes.
---

# AI workflow standards

Keep the project's language and conventions. Start with one workflow whose decisions and I/O need separate tests; don't create layers just to match a diagram.

**Documents first.** Every workflow you design or change is a node under the `fractal-docs` skill: write its PRD, design, acceptance criteria and test plan, and pass its blind review before any code. The contract and acceptance cases of step 1 live in those documents; steps 2–5 are the design's layer placement, and the blind review checks the design against them. Install `fractal-docs` alongside this skill. If `fractal-docs` is not available, read its `SKILL.md` and `references/process.md` from https://github.com/amitkuzi/skills/tree/main/fractal-docs; if that also fails, tell the user the skill is missing and do not write code.

1. **Define the contract.** State the trigger, typed input, result, required evidence, and possible side effects. Represent invalid input, insufficient evidence, unavailable dependencies, and denied operations separately. Define acceptance cases (the node's acceptance criteria) before changing behavior. Start new decision workflows in read-only mode.
2. **Manager orchestrates.** The entry point calls a Manager. It sequences reads, rules, model calls, validation, and any authorized effect through injected interfaces. Propagate cancellation and deadlines. Do not keep a database transaction open across inference.
3. **Engine owns the rules.** Use deterministic functions over explicit inputs for eligibility, transformations, evidence validation and action policy. An Engine may build a model request or validate its output; it never calls the model, network, database, clock, or environment. Keep mandatory decision rules in code, not only prompts.
4. **Adapter (Accessor) owns I/O.** Isolate model runtimes, MCP, APIs, databases and ontology loading. Map provider data and errors to small, project-owned contracts; bound payloads and deadlines. The ontology defines terms and relationships, not execution authority. Swap models or services at composition time without changing the rules.
5. **Validate decisions at the boundary.** Treat model output and retrieved content as untrusted data. Check schema, allowed IDs, evidence references, and current authorization using trusted state. Missing or contested evidence means abstain or request review. Never silently switch to a cloud provider, send, or write. For an authorized mutation, check permission and current state at execution, use idempotency where supported, and reconcile an uncertain outcome before retrying.
6. **Verify in layers.** Unit-test pure rules; test Manager branching using fakes; exercise actual adapters against isolated fixtures. Test through the entry point that users invoke. Evaluate model behavior separately against held-out, human-labelled cases in the target languages. Record the model, prompt, ontology/policy, and fixture versions. Report accuracy among accepted cases, coverage, wrong accepts and abstentions separately. Don't claim a live integration or model passed if it was skipped. For consequential changes, get an independent code and eval review after implementation when available (separate from the `fractal-docs` blind review, which is always required) and fix or report material findings.

For a new workflow, use the example and acceptance cases below. In the node's documents, each Expected becomes an AC phrased as behaviour, and the Layer column sets the test-plan Kind: Engine and Manager → unit, Adapter → integration, Entry point → e2e, Model eval → manual with the eval report as evidence.

## Worked example: route a service request

Recommend one queue from an existing versioned service ontology. Do not assign the request. This example uses synthetic data and assumes no provider, storage engine, or external tool.

### Shape

- **Manager:** load the authorized request snapshot, apply the eligibility Engine, call the optional decision Adapter, validate its candidate, return a result.
- **Engines:** check whether evidence is usable; validate candidate queue and cited records against routing policy.
- **Adapters:** read the request, load the ontology, and ask a chosen model for an allowed queue with evidence IDs. Keep individual adapters replaceable.
- **Contracts:** input is the request ID and bounded evidence records (ID, observation, provenance). Output is `recommended(queue_id, evidence_ids, versions)` or `review(reason, versions)`. Cancellation propagates; authorization failure is not a recommendation.
- **Observability:** log correlation ID, decision status, reason code, latency and version identifiers; avoid raw prompts, private evidence and credentials.

### Acceptance matrix

| Layer | Case | Expected |
| --- | --- | --- |
| Engine | Allowed queue, verified supporting evidence | Recommend the queue |
| Engine | Unknown queue or unrelated evidence ID | No recommendation; invalid candidate |
| Engine | Contradictory evidence | Review; preserve reason |
| Manager | No eligible evidence | Review; zero model calls |
| Manager | Dependency times out | Review or typed unavailable; no unapproved fallback |
| Manager | Caller cancels | Cancellation propagates without retry |
| Manager | Request denied | Denied; no model call |
| Entry point | Successful recommendation | No write or assignment |
| Adapter | Oversize, malformed, or unexpected output | Reject at the boundary |
| Model eval | Held-out examples in target languages | Report accuracy, coverage, wrong accepts and abstentions against a baseline |

If the application later needs assignment, define a separate authorized mutation path. Check the caller, target and current state at the point of action. Test retries against an isolated adapter and handle ambiguous outcomes before another write.

## Install

Version 0.2.0 · 2026-12-22 · [CHANGELOG](./CHANGELOG.md)

Requires the [`fractal-docs`](../fractal-docs) skill — install it the same way. Copy this folder to `.agents/skills/ai-standards/` for [Codex](https://learn.chatgpt.com/docs/build-skills) or `.claude/skills/ai-standards/` for [Claude Code](https://code.claude.com/docs/en/skills). Use `$ai-standards` or `/ai-standards`, respectively. For a user-wide install, put those paths under your home directory.
