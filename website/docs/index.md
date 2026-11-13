---
slug: /
sidebar_position: 1
---

# `sasvi`

`sasvi` is a Python SDK for SAS Visual Investigator and related Viya services. It
combines generated endpoint coverage with a handwritten layer for the workflows
people actually write: bound objects, typed errors, async parity, and a CLI.

## I want to...

<div className="task-grid">

- **[Get started in 5 minutes](./quickstart.md)**<br/>Install, authenticate, make your first call.
- **[Authenticate](./Guides/authentication.md)**<br/>Pick the right auth provider for your environment.
- **[Walk through a real workflow](./Guides/examples.md)**<br/>Open one of 10 end-to-end Jupyter notebooks.
- **[Fix a problem](./Guides/troubleshooting.md)**<br/>A decision tree from symptom to cause to fix.
- **[Have a question](./Guides/faq.md)**<br/>Short answers to the top onboarding questions.
- **[See a recipe](./Guides/recipes/index.md)**<br/>17 focused snippets for common tasks.
- **[Use async or scale up](./Guides/async.md)**<br/>`_async` siblings, fanout patterns, deadlines.
- **[Tune for production](./Guides/performance.md)**<br/>Retries, concurrency, connection pools.
- **[Build a search query](./Guides/search-dsl.md)**<br/>`Q` and `F` operators, geo, composition.
- **[Write tests](./Guides/testing.md)**<br/>Pytest fixtures, mock transports, async testing.
- **[Look up an API](./api/index.md)**<br/>Exact signatures for every public type.

</div>

## Learning path

If you're not sure where to start, follow this sequence:

1. **[Before you start](./before-you-start.md).** Collect the real VI values your
   examples will need.
2. **[Quickstart](./quickstart.md).** Prove the SDK works in your environment.
3. **[How-to guides](./Guides/index.md).** Pick the guide that matches your task.
4. **[Concepts](./concepts/index.md).** The mental model behind the client.
5. **[API reference](./api/index.md).** Exact signatures.

## What the SDK exposes

The handwritten public surface:

| Surface                                     | Purpose                                                |
| ------------------------------------------- | ------------------------------------------------------ |
| `sasvi.SVIClient`                             | The package entry point. It owns auth, config, and the services. |
| `sasvi.SVIConfig`, `RetryPolicy`, `HTTPLogPolicy` | Runtime configuration dataclasses.                |
| `client.documents`, `client.alerts`, `client.search`, `client.workflows`, `client.admin`, `client.custom` | The stable handwritten services mounted on `SVIClient`. Reference lists live at `client.admin.reference_lists`, insights at `document.insights`. |
| `client.auth`, `client.runtime_config`      | The resolved token provider and the `SVIConfig` the client is running with. |
| `sasvi.errors`                                | Typed exception hierarchy.                             |
| `sasvi.types`                                 | `Literal` aliases for closed-set strings, and each service's generated models and wire types (`sasvi.types.datahub`, `sasvi.types.sand`, ...). |
| `sasvi.values`                                | `UserRef`, `GroupRef` and chooser-value helpers.       |
| `sasvi.handles`                               | `RawBackedHandle` base for handle subclasses.          |
| `client.api.<service>`                      | Raw generated layer for endpoints not yet wrapped. Seven facades: `alerts`, `datahub`, `files`, `folders`, `sand`, `transport`, `workflows`. |

For the conceptual breakdown see [Client model](./concepts/client-model.md).

## Get help

- Search the docs (top right). Every page is indexed.
- **[FAQ](./Guides/faq.md).** Short answers to the top questions.
- **[Troubleshooting](./Guides/troubleshooting.md).** Map a symptom to its cause and its fix.
- **[Glossary](./concepts/glossary.md).** Terms used across the docs.
- Open an issue on [GitHub](https://github.com/sassoftware/SASVI/issues)
  with `sasvi --json doctor` output and the smallest snippet that reproduces it.
