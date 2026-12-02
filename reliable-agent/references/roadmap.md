# Example: a local catalog export

Use this format only when no project format already exists.

```markdown
# Catalog export roadmap
Updated: 2026-06-01

- [x] CAT-1 Select output columns | done | checked the local specification
- [ ] CAT-2 Verify sample output | blocked | needs a sanitized sample; depends on CAT-1
- [ ] CAT-3 Complete export | pending | depends on CAT-2
- [ ] CAT-4 Add a chart | skipped | outside requested scope

Next: obtain a sanitized sample for CAT-2. CAT-3 cannot start until CAT-2 passes.
```

If the sample is provided, first confirm that the test ran and that the expected columns match. Only then mark CAT-2 done and make CAT-3 the next item. If only some assertions pass, record the failure and keep CAT-2 open. If an external upload was attempted and the result is unknown, leave completion unverified and identify how to confirm it without repeating the upload. Do not store identities, raw logs or access links in the roadmap.
