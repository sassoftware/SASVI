# Changelog

All notable changes to the `sasvi` SDK are documented in this file. The SDK is
pre-1.0 and follows 0.x semver: breaking changes can land in any minor release
until 1.0 ships. Each entry lists every public-surface change so callers can
update with a single grep.

## 0.3.0 (2026-12-21)

- Changed. The Data Hub client is generated from the v12 spec (`svi-datahub-v12`), which
  developer.sas.com lists for Stable 2026.12. v12 only adds to v11. The raw layer gains
  `delete_relationship_field`, `delete_transaction_field`, `can_delete_relationship_field`,
  `can_delete_transaction_field` and `can_delete_stored_object_field`, each with its `_async`,
  `_detailed` and `_detailed_async` forms. `delete_stored_object_by_name` takes an optional
  `field`, which deletes only that field. Without it, the call still deletes the whole entity
  type. The raw `DataField`, `EntityTypeField`, `RelationshipTypeField` and
  `TransactionTypeField` models gain `encrypted_for_search`.
- Changed (breaking). On the raw layer, `DatahubAPI.delete_stored_object_by_name`,
  `DatahubAPI.delete_stored_object_by_name_async`,
  `DatahubAPI.delete_stored_object_by_name_detailed` and
  `DatahubAPI.delete_stored_object_by_name_detailed_async` return a `FieldDeletionError`
  (`sasvi.types.datahub.FieldDeletionError`) when Data Hub refuses the delete with a 400.
  Before, the 400 was undocumented and raised an `SVIError`. The model lists the blocking
  references.
  **Migration:** check the result for `FieldDeletionError`, or call
  `admin.entity_types.delete`, which still raises `AdminOperationError`.

## 0.2.2 (2026-12-21)

- Fixed. `admin.search_types.update` refused any SAND type that has events, and reading such a
  type through the generated model raised `ValueError`. SAND writes an event's timestamps as
  tokenized text such as `"{last_seen_at}"`, but the spec typed them as date-times. The
  `pointTimestamp`, `intervalStartTimestamp` and `intervalEndTimestamp` attributes of
  `sasvi.types.sand.TypeConfigurationEventFields` are now `str` instead of `datetime.datetime`.
- The Files client is generated from the files-v9 spec that developer.sas.com served on
  2026-12-17. That spec changes two descriptions on `updateFileFromTransferObject`, so only the
  docstring of `update_file_from_transfer_object` differs. The live suite ran on Stable 2026.11.

## 0.2.1 (2026-12-02)

- Fixed. The default `AuthorizationCodeTokenProvider` prompt raised `AuthConfigurationError`
  in a Jupyter notebook, because a kernel's standard input is not a terminal. In a running cell it
  now reads the code through the notebook's masked input box. Without a terminal or a running cell
  it still raises instead of waiting on standard input, which includes a notebook thread or task
  that asks for a token after its cell has finished. When the notebook cannot answer input
  requests, the error says how to finish the login with `svi.auth.authorize(code=...)`.

## 0.2.0 (2026-11-30)

- Changed (breaking). Removed workflow definition updates:
  `WorkflowDefinitionsService.update` and `WorkflowDefinitionsService.update_async`,
  `WorkflowDefinitionUpdate`
  (`sasvi.WorkflowDefinitionUpdate.*`, `sasvi.workflows.WorkflowDefinitionUpdate.*`),
  `WorkflowVariableDefinition`
  (`sasvi.WorkflowVariableDefinition.*`, `sasvi.workflows.WorkflowVariableDefinition.*`), and on the raw
  layer `update_workflow`, `update_workflow_async`, `update_workflow_detailed` and
  `update_workflow_detailed_async`. SAS no longer publishes `PUT /workflows/{workflowId}`.
  **Migration:** edit definitions in the Visual Investigator workflow designer.
- Changed (breaking). The raw Data Hub `EntityTypeExpression*` models require
  `type_`, because the Data Hub spec now does.
  **Migration:** pass `type_`.
- Changed (breaking). The package no longer has the `dev` and `perf` extras. They held
  the tools for working on `sasvi` itself.
  **Migration:** in a clone of the repository, run `uv sync --frozen`.
- Fixed. `reference_lists.create`, `create_from_values`, `create_from_mapping` and the item
  writes failed with 400 for two or more items under `alphabetical_sort=True`, the default.
- Fixed. Labels and descriptions passed to `create`, `update_metadata` and the item writes
  were ignored by the server. They are now stored, for `locale="en-US"` on a create
  (new `locale` argument on `create` and `create_async`) and for the locale the server
  showed on an update. `update_metadata`, `items.replace`, `items.append` and `items.upsert`
  take `locale` too, and raise `AdminOperationError` without it when the list reads the same
  in several locales. `create_from_values` and `create_from_mapping` now store the
  description too. `items.upsert` and a revived `items.append` keep the label and
  description that the new item leaves out.
  **Migration:** on a tenant without the `en-US` locale, pass `locale=` to a create with labels.
- Fixed. `pattern().find_paths()` and `count()` with no start id failed with 400.
- Changed. `paths_from` no longer sends `types` and the search's types and query. SAND ignored
  them next to a start object, and rejects them in the request version the SDK now names.
  **Migration:** on the raw layer, `paths_search` takes either `type` and `id` or `types` and
  `query`, not both.
- The Alerts, Data Hub and Workflows clients are generated from the specs that
  developer.sas.com served on 2026-11-30, when Stable 2026.11 was its newest release.
  The live suite ran on Stable 2026.10.

## 0.1.0 (2026-11-30)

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
- HTTP runs on `httpx2`, the maintained continuation of `httpx`. Pass `httpx2`
  objects where the SDK takes them (`timeout`, `limits`, and a `transport` or
  `proxy` in `sync_httpx_args` / `async_httpx_args`). With `verify_ssl=True`, TLS
  certificates are checked against the operating system's trust store.
- Built against and live-verified on SAS Viya Stable 2026.10, for Python 3.11 to 3.14.
