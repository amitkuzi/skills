# Export Skill — PRD draft v0.2
Status: implementation baseline approved by the owner. Release and live data export require separate authorization.

## Problem and outcome
A project cannot be handed to a new person, model, or machine if the agent's operating instructions are mixed with private data, lived only in chat, or refer to unavailable services. Export produces a portable package that can rebuild the same configured project within a defined scope. Same means equivalent business workflows, schemas, settings and in-scope records; it does not mean identical LLM wording, transferable login sessions or automatically replicated external services.

## Users and scope
A project owner who runs Codex or Claude Code and wants a repeatable local handoff, recovery, or migration. The first case is a Clientlids-style template with instructions, mail templates and an installation prompt, paired with a separate synthetic data restore. No live Clientlids or customer export during development.

## Functional requirements
1. A version-controlled export profile declares agent paths, allowed data sources, schema/adapter, classification, dependencies, and verification cases. Preview lists inclusions, exclusions, required connectors, and unsupported elements without exposing payload contents. Missing requirements fail visibly; no silent partial success.
2. Write two independently usable packages under the project root, in the canonical layout below. Use a new snapshot ID each run; use the existing EXPORT directory on Windows when its casing already exists. Do not modify the source project or overwrite an earlier export.
   - export/agent/<snapshot-id>/: roles, prompts, skills, workflow rules, templates, sanitized config, explicit source files or source revision and dependency versions, bootstrap prompt and rebuild/test instructions. No business records, credentials, session data, private logs or machine-specific state.
   - export/data/<snapshot-id>/: only the owner-selected datasets: schemas/migrations, records, required attachments and consistency metadata. Data export requires an explicit scope and known destination; do not use raw caches, full-home capture, chat history or connectors by default. Keep staging and output on the selected machine by default; never commit or upload generated bundles automatically.
3. Each manifest declares format version, project ID, snapshot ID, compatible schema, source revision when known, UTC timestamp, provenance, relative paths, counts and SHA-256. A paired run shares a snapshot ID; independent exports can pair only after project and schema compatibility validation. SHA-256 detects corruption, not trusted authorship.
4. The installer prompt explains how to recreate the project for a chosen runner and bind new keys/connectors outside the bundle. Restore verifies the bundle before reading instructions or copying payloads, targets a fresh sandbox by default, and refuses a nonempty destination. Imported prompts, instructions and scripts are inert until reviewed; scheduled jobs, outbound messaging, deployment and live connectors start disabled.
5. First supported sources: explicitly listed project files; CSV/JSON and attachments; SQLite via a consistent read-only source snapshot using its backup mechanism, not a live raw file copy. Other DB/cloud adapters can be represented in the manifest, not exported automatically in v1.

## Compact agent export (opt-in)
- Agent profiles: full (default) is the sanitized fidelity baseline; compact is a derived artifact; both emits both versions under the same snapshot with variant-specific manifests and a comparison report. The source and the full baseline remain unchanged. Data exports are never summarized, deduplicated or changed by this feature.
- Build a compact entry point by merging true duplicates, removing redundant explanations, and splitting rarely used detail into local references loaded only when relevant. Include every referenced item; no network lookups or external model calls unless explicitly authorized. Keep skill IDs, trigger routing, workflow prerequisites, fallbacks, tool/schema contracts, template variables, and exact required copy. Preserve precedence, approval gates, security rules and any conflict; never resolve a substantive conflict through summarization. Mark literal or machine-consumed blocks as protected and do not rewrite them.
- Record each stable requirement and its retained location, a summary of substantive changes, and effective token counts before/after using the same tokenizer and runner settings where available. Measure initial context and representative task context, including loaded references; distinguish measured counts from estimates and never count moved text as saved if the workflow still loads it. Report non-improvement rather than seeking a token target at the expense of behavior.
- Compare compact against the full baseline using the same inputs, target model/runtime and mock tools. Check selected skill, workflow steps, permission decisions, tool arguments and outputs, template variables, and blocked paths. Use representative positive and negative cases; record exact target models and results. All critical cases and protected invariants must pass. A failing, skipped or unrun required check marks compact unverified; do not select it for restore and offer the full variant. This is scoped equivalence, not a guarantee for every possible prompt or model.

## Safety and failure handling
Never package token values, session cookies, credentials, signing keys or .git history. Explicit allowlists, credential path/content checks, reject symlinks/reparse escapes and unsafe paths; no blind workspace ZIP. If a required file contains a secret, report the affected path without its value and fail; inability to verify encrypted/binary content is a visible limitation. Use owner-managed restricted storage for sensitive snapshots; do not claim encryption or access control that the skill does not provide. A data snapshot stays opt-in even if an agent snapshot is requested. Stage, validate, then finalize a complete bundle; cancel/failure cannot be mistaken for a valid export.

## Acceptance criteria
- Rebuild a representative Clientlids-style fixture in a clean workspace, with no access to its original paths, using only agent bundle + documented external dependencies. Verify role/skill IDs, rules, template variables, install prompt and one synthetic golden workflow in both tool-adapter documentation or both runners where available; report exactly what was run.
- Restore the separate synthetic data bundle. Check schema, row counts, referential integrity, attachment checksums and one end-to-end workflow; failed parity must produce a non-success result and a concrete reason.
- Negative tests: missing source, unsupported adapter, checksums changed, wrong project/schema pair, path escape and secret fixture. None may publish, overwrite source, enable automation or send a message.
- Compact acceptance: a synthetic Clientlids-ready fixture with duplicate rules and long reference text has a smaller measured initial context; all mandatory behavior tests pass, including approval, template rendering and fallback. Also test that an omitted guard or missing reference blocks compact promotion, and that bundled data hashes are unchanged by compact mode.
- A user can restore agent-only as a clean new deployment or restore paired bundles for migration. Data-only requires a compatible target project and is never interpreted as instructions.

## Non-goals and tradeoffs
No invented migration for arbitrary databases; no migration of credentials/identity, installed marketplace permissions, billing, active external state, or conversation history. Full snapshots before incremental runs. Local private destination first; cloud, encryption, incremental snapshots and broader adapters are separate work.

## Detailed Implementation Plan
1. After owner approval, create export/SKILL.md, README.md, LICENSE, PRD and portable example profile in the Skills repo.
2. Build a dependency-light CLI or helper for preview, export agent/data, verify and restore to a fresh directory; document Windows commands and shared conventions for Codex and Claude Code.
3. Add compact mode and a comparable baseline: protected invariants, traceability, tokenizer reports and parity gates.
4. Add synthetic data and test basic CRUD workflow, fixtures and negative cases. Compare restored behavior rather than bytes across models.
5. Read back exact repo change and test results. No push/publication unless authorized.

## Acceptance implementation (0.2.0)

Before finalizing a full-agent or data snapshot, perform an isolated trial
restore. An explicitly supplied, trusted test suite outside the project can
require attachment byte identity, SQLite row counts and typed row values, and
offline draft rendering with zero captured send calls. Required cases that
fail or cannot run reject the candidate and preserve previous snapshots.
Report outcomes against the exact manifest and suite hashes. Without a suite
the snapshot is a backup, not acceptance-ready. Model parity for compact
agents remains a separate, unmet acceptance criterion.
