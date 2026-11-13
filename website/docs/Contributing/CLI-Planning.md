---
sidebar_position: 3
---

# CLI planning

> **This is a planning document, not a description of the CLI.** It was written before `sasvi` had a
> command-line interface and records the shape it was meant to take. Much of it has since shipped:
> `sasvi doctor`, `sasvi whoami`, `sasvi version`, `sasvi auth`, `sasvi config`, `sasvi refs`, `sasvi entity`,
> `sasvi relationship`, `sasvi doc`, `sasvi search`, `sasvi alert`, `sasvi workflow`, `sasvi index`,
> `sasvi shape`, `sasvi profile` and `sasvi raw`, built on `typer` as this page recommends. Command groups that shipped do not
> necessarily carry every subcommand proposed below.
>
> Proposals that have **not** shipped, and that you should not treat as documentation: `sasvi
> services`, `sasvi workspace`, the plural `sasvi alerts` group (it shipped as the
> singular `sasvi alert`), and the `--type`, `--term`, `--geo-radius` and `--radius` flags on
> `sasvi search` (it takes a positional type and query instead).
>
> For what the CLI does today, read the [CLI guide](../Guides/cli.md).

This document captures the design philosophy, developer experience goals, and first-focus areas for
a future `sasvi` command-line interface.

The CLI should not try to expose every Python SDK method. It should be an implementation,
administration, diagnostics, and CI/CD companion for common Visual Investigator tasks.

## Product positioning

The Python SDK is the composable programming interface. The CLI is the operational front door.

```text
Python SDK: precise, composable, domain-rich
CLI: memorable, safe, diagnostic, automation-friendly
```

The CLI should be built on top of `SVIClient` and existing handwritten SDK domains:

```mermaid
flowchart TD
    A["sasvi CLI command"] --> B["Parse args/env/profile"]
    B --> C["Construct SVIClient"]
    C --> D["Call existing SDK domain method"]
    D --> E["Render table/text/json"]
```

The CLI should not introduce a second auth model, second HTTP client stack, or separate service
implementation. All product behavior should remain in the SDK.

## DX philosophy

Good CLIs optimize for user workflows rather than internal API structure. The CLI should follow
the same principle.

Good CLI design here means:

- common commands are short and memorable
- defaults are human-readable
- `--json` is available for automation
- errors include useful next steps
- mutations are explicit and safe
- environment discovery is easy
- CI/CD workflows are first-class
- advanced raw calls are possible, but not the main happy path

Avoid mechanically mirroring Python namespaces such as:

```bash
sasvi config reference-lists list
```

Prefer concise workflow-oriented nouns:

```bash
sasvi refs list
sasvi entity fields supplier
sasvi config export vi-config.zip
```

## Non-goals

The CLI is not an investigation UI replacement.

Do not prioritize rich interactive tasks such as:

- workspace visual layout and styling
- insight-cell composition
- adding routine document or alert comments
- complex alert disposition flows
- broad manual workflow task handling

Those tasks are better suited to the Visual Investigator UI or the Python SDK.

## Design principles

### One runtime

Every command should construct or reuse an `SVIClient`.

The CLI should use the same:

- token providers
- base URL normalization
- TLS and timeout settings
- retry behavior
- logging and redaction
- generated API and handwritten domain layers

### Human by default, JSON on demand

Default output should be readable:

```text
NAME                    LABEL                    ITEMS
alert_category          Alert Category           12
priority_cd             Priority                 4
```

Automation output should be explicit:

```bash
sasvi --json refs list
```

### Safe mutations

Mutating commands should support the right safety affordances:

- `--dry-run` where possible
- `--validate-only` where supported by the backend
- confirmation prompts for destructive operations
- `--yes` for automation
- clear summaries of what changed

### Actionable errors

Prefer:

```text
Invalid search field: party_name_stnd

The SAND search type for supplier does not expose this field.
Try:
  sasvi entity fields supplier
  sasvi search supplier "MJ Consulting"
```

Over dumping backend exceptions without guidance.

### Escape hatch, not escape lifestyle

Provide raw endpoint calls for diagnostics and custom extension endpoints:

```bash
sasvi raw get /svi-datahub/admin/cascadingData/investigation_result
```

But keep the main UX centered on typed VI workflows.

## Proposed top-level commands

Keep the top-level nouns small:

```bash
sasvi auth
sasvi doctor
sasvi whoami
sasvi config
sasvi refs
sasvi entity
sasvi relationship
sasvi doc
sasvi alert
sasvi search
sasvi workflow
sasvi raw
```

Not every noun needs to ship in v1.

## Highest-value task areas

### P0: Environment diagnostics

Commands:

```bash
sasvi doctor
sasvi whoami
sasvi version
sasvi services
```

Use cases:

- verify base URL, auth, and TLS
- confirm the current user or server identity
- confirm service availability
- check SDK and Viya compatibility
- produce support-friendly diagnostics

Why first:

- universal need
- low risk
- useful in CI and support

### P0: Configuration export and import

Commands:

```bash
sasvi config export vi-config.zip
sasvi config inspect vi-config.zip
sasvi config import vi-config.zip --validate-only
sasvi config import vi-config.zip --yes
```

Use cases:

- backup configuration
- move config between environments
- validate SAND configuration before import
- support deployment pipelines

Why first:

- file-oriented workflows fit CLI very well
- high implementation/admin value
- already backed by SDK bundle objects

### P0: Reference lists

Commands:

```bash
sasvi refs list
sasvi refs show alert_category
sasvi refs items alert_category
sasvi refs create risk_level --from-values "Low" "Medium" "High"
sasvi refs create risk_level --from-csv risk_level.csv
sasvi refs update risk_level --from-csv risk_level.csv
sasvi refs validate risk_level HIGH LOW UNKNOWN
sasvi refs export risk_level risk_level.json
```

Use cases:

- discover configured reference data
- create normal reference lists
- update deployment reference values
- validate incoming data before import
- script reference-list migration

Why first:

- common implementation task
- simple data shape
- strong existing SDK support
- good CI validation use case

### P0: Entity and relationship metadata discovery

Commands:

```bash
sasvi entity list
sasvi entity show supplier
sasvi entity fields supplier
sasvi entity children investigation
sasvi entity refs investigation
sasvi entity events investigation
sasvi relationship list
sasvi relationship between supplier organisation
```

Use cases:

- find real field names
- inspect required/read-only fields
- find constrained reference-list fields
- discover child entities
- discover valid relationship types
- troubleshoot invalid-field errors

Why first:

- read-only
- heavily used during implementation
- reduces UI and notebook friction

### P1: Simple search

Commands:

```bash
sasvi search supplier "MJ Consulting"
sasvi search --type supplier --term party_name="MJ Consulting"
sasvi search --type location --geo-radius 33.5,-112.1 --radius 10km
```

Use cases:

- verify data exists
- find document IDs
- smoke test SAND configuration
- support demos and debugging

Why P1:

- highly useful
- advanced search DSL can become awkward in CLI form

### P1: Document read and inspection

Commands:

```bash
sasvi doc get supplier 600E...
sasvi doc fields supplier 600E...
sasvi doc children investigation 526b...
sasvi doc links supplier 600E...
sasvi doc attachments supplier 600E...
```

Use cases:

- inspect a single record
- confirm field values
- debug relationships and attachments
- feed JSON output into scripts

Why P1:

- read-only document diagnostics are useful
- mutation requires more validation design

### P2: Bulk document validation and mutation

Commands:

```bash
sasvi doc validate supplier suppliers.csv
sasvi doc create supplier --from-json supplier.json
sasvi doc update supplier --id-column supplier_party_id --from-csv updates.csv --dry-run
```

Use cases:

- validate CSV/JSON before import
- create fixture data
- update test tenants

Why not P0:

- field conversion complexity is high
- row-level errors must be excellent
- mutations need safety and rollback thinking

### P2: Alerts

> **Shipped (2026-09)** as the singular `sasvi alert` group, matching `sasvi entity` and `sasvi doc`:
> `list`, `get`, `history`, `versions`, `scorecard`, `events`. Alert creation and dispositions
> stay in the SDK. See the [CLI guide](../Guides/cli.md#alerts).

Commands:

```bash
sasvi alerts list
sasvi alerts show 10001
sasvi alerts create --from-json alert.json
```

Use cases:

- verify alerting works
- inspect recent alerts
- create test alert events

Lower-priority commands:

```bash
sasvi alerts comment 10001 "Reviewed"
sasvi alerts assign 10001 --to sas
sasvi alerts disposition 10001 ...
```

Why P2:

- alert listing/showing is useful
- routine alert work is usually UI-driven

### P2: Raw custom endpoint calls

Commands:

```bash
sasvi raw get /svi-datahub/admin/cascadingData/investigation_result
sasvi raw post /extension/path --json payload.json
```

Use cases:

- diagnostics
- extension endpoints
- support workflows
- custom endpoint examples

Why P2:

- useful escape hatch
- should not become the primary CLI experience

### P3: Workflow tasks

> **Shipped (2026-09)** as `sasvi workflow definitions|processes|tasks` (`list`, `get`, `revisions`,
> `start`, `suspend`, `resume`, `cancel`, `claim`, `release`). `tasks complete` is still a
> follow-up because its action payload needs its own design. See the
> [CLI guide](../Guides/cli.md#workflows).

Commands:

```bash
sasvi workflow tasks --mine
sasvi workflow task show <id>
sasvi workflow task complete <id> --variables vars.json
```

Why P3:

- useful for specialized automation
- not as universal as config/reference/entity diagnostics

### P3: Workspaces and insights

Potential commands:

```bash
sasvi workspace list investigation 123
sasvi workspace export investigation 123 workspace.json
```

Why P3:

- workspace and insight creation is visual and better suited to Python or UI
- read/export may still be useful for diagnostics

## Recommended v1 scope

Ship a small CLI that is excellent rather than broad:

```bash
sasvi doctor
sasvi whoami

sasvi config export <path>
sasvi config inspect <path>
sasvi config import <path> --validate-only

sasvi refs list
sasvi refs show <name>
sasvi refs items <name>
sasvi refs create <name> --from-values ...
sasvi refs create <name> --from-csv ...
sasvi refs validate <name> ...
sasvi refs export <name> <path>

sasvi entity list
sasvi entity show <name>
sasvi entity fields <name>
sasvi relationship between <from> <to>

sasvi search <type> <query>
sasvi doc get <type> <id>

sasvi raw get <path>
```

This provides setup, diagnostics, deployment, reference data, metadata discovery, simple search, and
read-only document inspection without becoming a second full SDK.

## Implementation direction

Use a dedicated CLI module, for example:

```text
src/sasvi/cli/
  __init__.py
  app.py
  output.py
  client.py
  commands/
    doctor.py
    config.py
    refs.py
    entity.py
    search.py
    doc.py
    raw.py
```

Expose it through package metadata:

```toml
[project.scripts]
sasvi = "sasvi.cli.app:app"
```

Recommended implementation library:

- `typer` if adding a dependency is acceptable
- `argparse` if avoiding dependencies is more important than CLI ergonomics

Given the DX goal, `typer` is likely the better fit.

## Output contract

Every command should support:

- human-readable default output
- `--json` for structured output
- `--raw` where the SDK object has meaningful raw payload access
- non-zero exit code on failures

Prefer JSON-safe SDK record serialization:

```python
record.to_dict()
```

Over returning live SDK objects.

The `--json` contract (implemented):

- stdout carries one document, `{"schema": "sasvi.<command>/<n>", "data": <payload>}`; a JSON-mode
  error is `{"schema": "sasvi.error/1", "error": {"message", "hint", "status", "exit_code"}}` on
  stderr.
- `<command>` is the command path joined with dots. `<n>` starts at 1 and goes up on any
  incompatible change to that command's payload (field removed or renamed, type changed or
  narrowed, required made optional). Adding a field is compatible.
- Each payload is a pydantic model in `sasvi.cli.schemas.models` (`DATA_TYPES`); versions live in
  `sasvi.cli.schemas.SCHEMA_VERSIONS`. `python -m tools.build_cli_schemas` writes the JSON Schema
  files into `src/sasvi/cli/schemas/json/`, which ship in the wheel, and `--check` in
  `tools.verify` fails on a stale file.
- A new command needs an entry in both registries; `tests/cli/test_cli_schemas.py` fails without
  it, and the CLI test fixtures validate every `--json` document a test produces.

## Authentication and profiles

Start with existing SDK environment support:

```bash
SASVI_BASE_URL=https://viya.example.com
SASVI_ACCESS_TOKEN=...
sasvi doctor
```

Also support:

```bash
SASVI_USERNAME=...
SASVI_PASSWORD=...
sasvi refs list
```

Named profiles (implemented):

```bash
sasvi profile set dev --base-url https://dev.example.com
sasvi profile use dev
sasvi auth login
```

Rules that hold the design together:

- One resolver, `sasvi.settings.resolve_settings`, decides every setting for `SVIClient.from_env`
  and for every command. Precedence: explicit overrides, process environment, `.env`, profile,
  login cache (credential only, and only for its own origin).
- The library reads a `.env`, a profile or the login cache only when asked; the CLI always asks.
  Neither writes `os.environ` (except `sasvi.cli.maybe_inject_cached_token`, whose job that is).
- `profiles.toml` holds `base_url`, `verify_ssl`, `client_id` and `auth` only. A secret-looking
  key makes the file unreadable. The file is written `0600` and never through a symlink.
- Each profile has its own login cache, `token-<profile>.json`, next to `token.json`.
- Selection: `--profile`, then `SASVI_PROFILE`, then the default from `sasvi profile use`.

## Success criteria

The CLI is successful if implementation teams use it to:

- verify environments quickly
- move and validate configuration bundles
- manage normal reference lists
- discover fields and relationship metadata
- find records and inspect documents
- script repeatable setup checks in CI/CD

It is not successful if it becomes a thin, sprawling mirror of every Python SDK method.
