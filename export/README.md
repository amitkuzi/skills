# Export Skill

Package a project for local handoff, recovery or migration. Save the agent's
instructions, skills, templates and reviewed source separately from opted-in
datasets. Restore to an isolated inspection directory; authorize integrations
and activate reviewed files separately.

**Current build:** run **python export_skill.py --version** for the canonical
version and build date. This build requires Python 3.11+ and has no Python
dependencies. The test suite was developed on Windows; other runners should
verify inside their own trusted local workspace.

## Quick start on Windows

From this skill folder in PowerShell (or use the full script path):

    python export_skill.py demo --destination "$env:TEMP\ExportDemo01"

Choose a new directory name on each run. The offline demo creates a tiny lead
project; previews and exports both package types; verifies and restores the
full agent with the data into **restored**; and checks a synthetic draft
against an actual committed SQLite WAL row. No mail is sent. **COMPARISON.json**
is written in the compact candidate.

## Use it with Codex or Claude Code

- In Codex, place the reviewed **export/** skill folder (including its Python
  helper, not just SKILL.md) inside the approved project or user skills
  directory. In Claude Code, use the chosen project's **.claude/skills/**
  directory or the explicitly selected user skills directory. Use the manual
  CLI if your host does not discover local skills. Do not install both
  variants of any restored skill.
- Open the intended workspace after review. Ask:
  “Use the export skill. Preview an agent-only handoff for this project,
  with its approved prompts, skills and templates. Do not export data.”
- For data, name the exact dataset IDs and local destination. Do not authorize
  a cloud share, customer-mail export or live connector by supplying a profile.

## Use the CLI on an actual project

Use example data first. The project owns a reviewed, versioned
**export.profile.json**; see [examples/export.profile.json](examples/export.profile.json)
for a workable Clientlids-style synthetic profile. The demo generates its file
layout. For a different project replace project ID, schema, exact allowlisted
paths and conditions; don't reuse the example's data flags.

    python export_skill.py preview --project "D:\Development\Example" --profile export.profile.json --kind both --variant both --dataset leads
    python export_skill.py export --project "D:\Development\Example" --profile export.profile.json --kind both --variant both --dataset leads --confirm-data

The commands print JSON. Use the returned path under **packages.agent** and add
**/full** for usable baseline; use **packages.data** without a suffix:

    python export_skill.py verify --agent "<packages.agent>/full" --data "<packages.data>"
    python export_skill.py restore --agent "<packages.agent>/full" --data "<packages.data>" --destination "<new-local-dir>"

Agent-only export is the default; omit **--data** to verify or restore agent
alone. Data-only restore requires **--project-id** and **--schema** of the
intended compatible workspace. It still creates a new quarantine directory,
never writes directly to the target project.

    <project>/export/
      agent/<snapshot-id>/
        full/      manifest.json, payload/, INSTALL-PROMPT.md, REBUILD.md
        compact/   (optional, adds COMPARISON.json; not restore-eligible)
      data/<snapshot-id>/
        manifest.json, payload/
      reports/<snapshot-id>/ACCEPTANCE.json

An existing **EXPORT** case is preserved. Paired output shares a snapshot ID.
Independent snapshots can combine only if the project ID and schema match.
An already existing restore target is refused. Restore uses **agent-review**
and **data-review**, with every copied file carrying an added **.inert**
suffix. Unreviewed content remains inert and is not placed in an active runner
directory. Read **RESTORE-REPORT.json**, inspect and verify the payload, then
follow the original **INSTALL-PROMPT.md.inert** and **REBUILD.md.inert**
in a separate clean workspace. Bind new credentials outside the bundle. Keep
schedules, outbound actions, deploy and live connectors off until approved.

## Acceptance checks on export

Every export with a full agent or data stages a temporary quarantined restore
and verifies the restored bytes before publishing that snapshot. A compact-only
candidate is not restored. For functional acceptance, pass an operator-reviewed
suite from **outside** the source project; do not copy expected values out of
the candidate being tested. The [synthetic suite](examples/acceptance.json)
illustrates file SHA-256, SQLite count, SQLite row-by-key, and draft rendering:

    python export_skill.py export --project "<project>" --kind both --variant both --dataset leads --dataset attachments --confirm-data --acceptance "<trusted-folder>/acceptance.json"

Pick cases for the actual scope (e.g., an agent-only suite should not require a
database). All listed cases are required. A failed, missing, or skipped required
case exits with code 2, prints the failure report as JSON, and leaves the last
completed snapshot unchanged. A suite is not read automatically from a project
or package. A plain export remains a backup and reports NOT_CONFIGURED and
ready=false even when its trial restore passes. The profile's verification_cases
are human-readable notes, not executable tests.

Read the JSON path in acceptance_report. It records case IDs and outcomes,
the exact manifest and suite hashes, scope and verifier version; no actual
row values or rendered messages are logged in the acceptance report. These
are local records, not cryptographic attestations. A passing full/data report
never promotes the compact agent. The draft check uses a local renderer and
mail test double, not an LLM or live account.

## Profile fields

- **profile_version** (=1), **project_id**, **schema**, optional **source_revision**
  (explicit Git SHA or null). **dependencies** are review metadata, pinned as
  **name==version**; include stack-specific lockfiles separately if appropriate.
- **agent** lists exact UTF-8 files with classifications: **agent**, **template**,
  **sanitized-config**, **source** or **reference**. No data files in this list.
- **datasets** lists IDs and files; select each with **--dataset**. Supported
  adapters: UTF-8 **csv**, **json**, **attachments**, and **sqlite** (online
  read-only backup, integrity and foreign-key checks; BLOBs and virtual tables
  refused). Text schema/migration files can be included as attachments.
  Opaque attachments require **allow_opaque: true** and remain visibly
  **not fully verified**. Classification: **synthetic**, **internal**, or
  **sensitive**. Unsupported adapters are visible in preview, not silently skipped.
- **required_connectors**, **verification_cases**, and **excluded** are explicit
  short strings. Connectors are documented, never called or enabled.
- **compact** declares one Markdown entry, exact duplicate paragraphs, exact
  prose to move to references with when-to-load conditions, required markers
  mapped by stable IDs, and literal fragments to leave byte-identical. Treat
  binding rules and required copy as protected; avoid freeform paraphrase.
  The baseline and data remain untouched. Run with **--variant both** to keep
  the usable baseline and see the comparison. The report gives exact UTF-8
  bytes and lexical token estimates (not model-token telemetry), both initial
  and with all references loaded. Compact cannot be used for restore until a
  future release supports verified runner/model behavior and routing parity.

## Safety and limits

Choose owner-controlled local storage; no network access, encryption, signing
or ACL provisioning is implemented. Only allowlisted regular files are read;
symlinks/reparse points, nonportable paths, credential paths, common secret
patterns and hard links are refused. Credential heuristics are not a guarantee:
review both text and opaque attachments before any later transfer. The profile
is not a permission grant. Immutable snapshots should be treated as read-only
and kept out of Git. Contents are capped at 64 MiB per file; use only a trusted
local directory without simultaneous untrusted writers. JSON/CSV/attachment
sources must be quiesced for a coordinated point-in-time data export; SQLite
backup is consistent per database, not across a group of unrelated files.

The fixtures exercise mocked workflow results and static compaction, not live
Codex/Claude model behavior. Checksums detect corruption and do not prove
authorship. Verify expected provenance through a trusted channel before use.
Warnings do not authorize password disclosure, deployment or message sends.

## Run tests

    python -B -m unittest -v

The suite drives the CLI with synthetic inputs, including separate compatible
snapshots, DB rows committed to WAL, checksums, non-overwrite, missing guards
and references, refused opaque data/secret patterns, and compact-restore blocking.
