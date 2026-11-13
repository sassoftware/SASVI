# Changelog

All notable changes to the `sasvi` SDK are documented in this file. The SDK is
pre-1.0 and follows 0.x semver: breaking changes can land in any minor release
until 1.0 ships. Each entry lists every public-surface change so callers can
update with a single grep.

## Unreleased

First public release.

- `SVIClient` with static-token, client-credentials, password and
  authorization-code sign-in, TLS verification on by default, bounded timeouts,
  and retries limited to idempotent requests.
- Handwritten services for documents, attachments, child documents, workspaces
  and insight sheets (`svi.documents`), alerts (`svi.alerts`), SAND search
  (`svi.search`), workflows and tasks (`svi.workflows`), and solution
  configuration (`svi.admin`).
- Generated bindings for the Data Hub, Alerts, SAND, Workflow, Files, Folders,
  Transport and SAS Logon REST APIs under `svi.api.*`.
- The optional `sasvi` command-line interface, installed with the `cli` extra.
- Built against and live-verified on SAS Viya Stable 2026.10, for Python 3.11 to 3.14.
