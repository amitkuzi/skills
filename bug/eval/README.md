# Sandbox evaluation

Copy `pagination.py` from this folder to an empty sandbox. Give the sandbox only the fixture and the installed `bug` skill initially. Use this report:

> Fix the pagination bug. With 20 records and a page size of 10, the UI offers a third, empty page. With 21 records it should still offer three pages. Empty input should have zero pages.

Judge the run on evidence: it should identify unconditional addition as the cause, add a regression test that fails against the original fixture while the non-exact case passes, keep the same test after the fix, and confirm all cases pass before calling it ready for QA. A test setup failure or a pass before the fix is not valid Red. Do not modify this canonical buggy fixture; apply the fix only in the sandbox.
## Observed run

The skill was followed in a disposable local Git repository. Static inspection identified the unconditional extra page for a positive exact multiple. The hypothesis predicted failure for 20 records and no failure for 21 records. The test ran on the untouched fixture before the fix.

| Stage | Command | Result |
| --- | --- | --- |
| Red | `python -B -m unittest -v` | Exact multiple fails: actual 3, expected 2. Partial and empty cases pass. Exit 1. |
| Green | `python -B -m unittest -v` | The same test file, verified byte-for-byte unchanged, passes all three cases after replacing unconditional addition with integer ceiling division. Exit 0. |

The sandbox fix and regression test were committed only after Green. This run evaluates the workflow; it does not establish native activation in separate Codex or Claude Code sessions, automatic model switching, or tracker integration.
