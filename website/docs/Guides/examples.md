# Examples

This page is for the practitioner who wants longer walkthroughs than the task guides.

## Documentation tiers

Use the docs layers for different questions:

- guides for task-shaped examples you can adapt quickly
- concepts for the mental model behind the handwritten layer
- API reference for the exact bound methods and parameters
- notebooks for broader exploratory flows and longer end-to-end sequences

## Notebooks

- [`examples/documents_examples.ipynb`](https://github.com/sassoftware/SASVI/blob/main/examples/documents_examples.ipynb) for document, child-document, insight, and workspace flows
- [`examples/insights_examples.ipynb`](https://github.com/sassoftware/SASVI/blob/main/examples/insights_examples.ipynb) for insight cell builders and sheet layout patterns
- [`examples/workspaces_examples.ipynb`](https://github.com/sassoftware/SASVI/blob/main/examples/workspaces_examples.ipynb) for a workspace-focused walkthrough of nodes, relationships, layout, duplication, and cleanup
- [`examples/alerts_examples.ipynb`](https://github.com/sassoftware/SASVI/blob/main/examples/alerts_examples.ipynb) for alert retrieval, scenario-fired events, and alert creation patterns
- [`examples/admin_examples.ipynb`](https://github.com/sassoftware/SASVI/blob/main/examples/admin_examples.ipynb) for `sasvi.admin` metadata, reference lists, stored GeoJSON shapes, and search synonyms
- [`examples/bulk_examples.ipynb`](https://github.com/sassoftware/SASVI/blob/main/examples/bulk_examples.ipynb) for bulk document/link upsert and async-job submission
- [`examples/custom_endpoints/custom_endpoints_cascading_data.ipynb`](https://github.com/sassoftware/SASVI/blob/main/examples/custom_endpoints/custom_endpoints_cascading_data.ipynb) for a low-level `sasvi.custom` cascading-reference-data workflow
- [`examples/custom_endpoints/custom_endpoints_entity_fields.ipynb`](https://github.com/sassoftware/SASVI/blob/main/examples/custom_endpoints/custom_endpoints_entity_fields.ipynb) for a low-level `sasvi.custom` workflow that adds an attribute to an internal entity type
- [`examples/search_examples.ipynb`](https://github.com/sassoftware/SASVI/blob/main/examples/search_examples.ipynb) for search result hydration and advanced SAND helpers
- [`examples/workflows_examples.ipynb`](https://github.com/sassoftware/SASVI/blob/main/examples/workflows_examples.ipynb) for workflow task and process-start flows

## Running the notebooks

Each notebook builds its client with `SVIClient.from_env()`, which reads `SASVI_BASE_URL`
and one set of credentials: `SASVI_USERNAME` and `SASVI_PASSWORD`, `SASVI_CLIENT_ID` and
`SASVI_CLIENT_SECRET`, or `SASVI_ACCESS_TOKEN`. TLS verification stays on. For a tenant
with a self-signed certificate, set `SASVI_VERIFY_SSL` to the path of its CA bundle, or to
`false` on a test tenant only. Each notebook loads a `.env` file from the repository root
with `python-dotenv` when there is one.

The package is not on PyPI, and neither `python-dotenv` nor
Jupyter is a dependency of `sasvi`, so install all three from their sources:

```bash
pip install "git+https://github.com/sassoftware/SASVI.git" python-dotenv jupyter
```

Set the variables in your shell, or put them in `.env` at the repository root (it is
git-ignored), then start Jupyter from the `examples/` directory.

Only `search_examples.ipynb` is read-only. Every other notebook writes to the tenant only
after you set `RUN_WRITES = True` in its settings cell. Reads run first; the writes change
only objects the notebook creates, and its clean-up cell deletes them. Some writes cannot be
undone:

- `alerts_examples.ipynb` rates and dispositions alerts that already exist, and the alert it
  creates stays on the tenant (the clean-up closes it when the domain offers a disposition
  that closes at once and needs no input).
- `admin_examples.ipynb` creates a reference list, which the API can only archive, not delete.
- `custom_endpoints/custom_endpoints_entity_fields.ipynb` adds a field to an entity type for
  good.

Run writes against a non-production tenant.

## Companion pages

- [Alert creation notebook walkthrough](../Guides/Examples/Alert-Creation-Notebook.mdx)
- [Workspace notebook walkthrough](../Guides/Examples/Workspace-Copy-Notebook.mdx)
- [Custom endpoint cascading-data notebook walkthrough](../Guides/Examples/Custom-Endpoint-Cascading-Data-Notebook.mdx)

## How to use them

- start with [Before You Start](../before-you-start.md) if you do not yet know your VI values
- start with [Quickstart](../quickstart.md) if you have not connected a client yet
- use the guides when you want the shortest working snippet for one task
- use the notebooks when you want end-to-end sequences instead of focused snippets
- keep the [API reference](../api/index.md) open when you want exact method signatures
