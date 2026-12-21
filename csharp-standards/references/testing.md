# Testing

## When a test is mandatory

- A new public method on an injected service or interface.
- Any change to Engine logic (Engines are pure — they are the cheapest and highest-value tests).
- Any bug fix: first a failing test reproducing the bug, then the fix.
- Any change to a Manager's orchestration order or validation branches.

## Unit vs integration

| Kind | Scope | Doubles |
|---|---|---|
| Unit | Engine (no doubles needed), Manager (Accessors + Engines doubled) | mock only interfaces we own |
| Integration | Accessor against a real store (Testcontainers / Atlas test DB), API through the full pipeline | no mocks of our own code |

Never mock `DbContext`, an HTTP client, a driver, or any third-party type. If the test needs
one, it is an integration test.

Each test carries the TP ID of its test-plan row (xUnit `[Trait("TP", ...)]`, NUnit
`[Property("TP", ...)]`, MSTest `[TestProperty("TP", ...)]`).

## Naming

`MethodName_Scenario_ExpectedOutcome`

```
SubmitAsync_CustomerInactive_ReturnsRejected
Apply_CouponExpired_IgnoresCoupon
```

## Structure

- Arrange / Act / Assert, separated by blank lines, no comments needed.
- One logical assertion per test; use a fluent assertion library for readable failures.
- No `Thread.Sleep`; no shared mutable static state between tests.
- Test data built through a builder or `record` `with`-expression, not copy-pasted literals.

## Test plan per node

Every node has a test plan (a `test-plan.md` file, or the Test plan section of a task's
`task.md` — see the `fractal-docs` skill). It is written before implementation, derived from the node's
acceptance criteria, and lists:

1. The AC ID each row proves — every AC has at least one row
2. Method / behavior under test
3. Happy path
4. Validation failures (one row per branch)
5. Edge cases (empty, null, boundary, cancellation)
6. The kind of each case: unit, integration, `e2e` or `manual` (manual rows name the evidence
   they record; `e2e` and `manual` are mainly for project and module acceptance)

The test plan is implemented by the counter model — see `counter-model-review.md`.

## Gates

- All tests pass before a PR is opened.
- Coverage does not decrease. New Engine code is covered at line level.
- A PR that changes behavior without touching a test is rejected by default.
