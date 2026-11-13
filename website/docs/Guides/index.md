---
sidebar_position: 1
---

# How-to guides

These pages are for the practitioner who already believes the SDK can work and now
needs to do a specific task.

## By topic

### Setup

- [Authenticate a client](./authentication.md). Pick the right token provider.
- [Understand SVIClient and API layers](./SVIClient-and-API-Layers.md). The layer
  picker for new users.
- [Discover your environment](./discover-your-environment.md). Find real entity
  type names, ids, queues, domains.

### Core workflows

- [Read and update documents](./documents.md). Bound-object document operations, filtered
  and batch reads, typed history, relationship-link edits and audit trails.
- [Work with entity types](./entities.md). Typed payload shapes and entity-type metadata.
- [Bulk operations and async jobs](./bulk-operations.md). High-volume document writes.
- [Create and work alerts](./alerts.md). Alert lifecycle, dispositions, SFEs.
- [Write insight sheets](./insights.md). Note cells, tables, maps, timelines, networks.
- [Search data](./search.md). The fluent search builder.
- [Work workflow tasks](./workflows.md). Claim, then complete with actions.

### Reference and DSLs

- [Search DSL reference](./search-dsl.md). Every `Q` / `F` operator.
- [Manage stored GeoJSON shapes](./shapes.md). `client.admin.shapes`.
- [Manage search synonyms](./synonyms.md). `client.admin.synonyms`.
- [Use configuration APIs](./configuration.md). Bundles, validation, entity types.
- [Manage reference lists](./reference-lists.md). `client.admin.reference_lists`.

### Production

- [Use the `sasvi` CLI](./cli.md). `sasvi doctor`, `sasvi raw`, `sasvi config`, `sasvi index`,
  `sasvi workflow`, `sasvi alert`.
- [Install into the SAS Viya Python](./sas-viya-python.md). `sas-pyconfig`, so
  PROC PYTHON and SAS Studio can `import sasvi`.
- [Async deep dive](./async.md). Patterns, pitfalls, debugging.
- [Performance and scale](./performance.md). Retry tuning, concurrency, batching.
- [Testing](./testing.md). Pytest fixtures, mock transports, async tests.

### Help

- [Troubleshooting](./troubleshooting.md). Symptom, cause, fix.
- [FAQ](./faq.md). Short answers to the top onboarding questions.

### Cookbook

- [Recipes](./recipes/). 17 focused, copy-paste snippets for common tasks.

### Examples and integration

- [Call custom extension endpoints](./custom-endpoints.md).
- [Use the SDK from MCP servers](./mcp-auth-and-clients.md).
- [Run the notebook examples](./examples.md). 10 end-to-end walkthroughs.

## Guide style

Each guide starts with the smallest useful example, then adds options, then points
to the exact reference page for parameter-level detail.

Use [Notebook examples](./examples.md) when you want longer exploratory sequences
instead of the shortest task-focused path.

If you are completely new to these docs, start with
[Before You Start](../before-you-start.md) before you jump into a task page.
