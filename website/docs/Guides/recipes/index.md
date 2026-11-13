# Recipes

Short snippets for the jobs the SDK gets asked to do every day. Each recipe is one
runnable code block and a paragraph of framing. Skim the table, copy the recipe you
need, replace the placeholders, run it.

These are not tutorials. For a walked-through workflow, see
[Examples](../examples.md) and the notebooks it links.

## Index

| Recipe | Topic |
| --- | --- |
| [Fetch and update an alert](./fetch-and-update-alert.md) | Move an alert to a queue and record the move in a comment. |
| [Bulk upsert 1000 documents](./bulk-upsert-1000-documents.md) | A bulk write with per-row result introspection. |
| [Search across two entity types](./search-across-two-entity-types.md) | Multi-type `Search.types(...)` with field projection. |
| [Disposition with prompts](./disposition-with-prompts.md) | Handle `DispositionPromptRequiredError` and retry cleanly. |
| [Async fanout pattern](./async-fanout-pattern.md) | `asyncio.gather` plus a semaphore throttle over the `*_async` siblings. |
| [User and group fields](./user-and-group-fields.md) | `UserRef` and `GroupRef` field updates. |
| [Flaky tenant retry tuning](./flaky-tenant-retry-tuning.md) | Retry keywords for a tenant with intermittent 503s. |
| [Export and diff configuration](./export-then-diff-config.md) | Export config bundles from two tenants and diff them. |
| [Re-index after a configuration change](./reindex-after-config-change.md) | Unsearchable index, then `start_full()`, then `make_searchable()`. |
| [Create and walk a relationship](./relationships-create-and-walk.md) | Create a typed relationship and list neighbors. |
| [Claim and complete a workflow task](./workflow-claim-complete.md) | Claim a task, then complete it with an action and document field changes. |
| [Paginate with `iter`](./pagination-with-iter.md) | The generator pattern for paginated `list`-style results. |
| [From search to bound objects](./from-search-to-bound-objects.md) | Hydrate `SearchHit`s into bound `Document` / `Alert` instances. |
| [Geo radius query](./geo-radius-query.md) | `F.geo_radius` composed with `Q.text`. |
| [Preview a search request as curl or Python](./preview-request-as-curl.md) | Capture, share, snapshot, or log a call with `*_preview().to_curl()` or `.to_httpx()`. |
| [Validate input against a reference list](./reference-list-validate-and-load.md) | Validate user input and surface bad values cleanly. |
| [Mock the SDK in pytest](./mock-sasvi-for-pytest.md) | Stub `SVIClient` with `object.__new__` and monkeypatch. |

## Conventions

Every recipe assumes you have already built and authenticated an `SVIClient`:

```python
import sasvi

client = sasvi.SVIClient.from_env()
```

Recipes leave out `try` / `except` unless the exception is the topic. To recover from
a typed exception, see the [Errors reference](../../api/generated/sasvi/errors.md)
and the [Troubleshooting hub](../troubleshooting.md).

## Go further

- [Examples notebooks](../examples.md). Long-form walkthroughs.
- [API reference](../../api/index.md). Exact method signatures.
- [Errors reference](../../api/generated/sasvi/errors.md). The typed exception hierarchy.
