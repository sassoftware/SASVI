# Examples

- [`documents_examples.ipynb`](./documents_examples.ipynb): document-centric
  usability examples, including comments, attachments, images, insights,
  workspaces, history, relationships, and child entities.
- [`insights_examples.ipynb`](./insights_examples.ipynb): typed insight cell
  examples for text, image, table, summary, map, timeline and network cells.
- [`workspaces_examples.ipynb`](./workspaces_examples.ipynb): workspace-centric
  usability examples for listing, reading, creating, styling, duplicating, and
  cleaning up workspace graphs.
- [`alerts_examples.ipynb`](./alerts_examples.ipynb): reading alerts and their
  scenario-fired events, then creating an alert, rating it and closing it with a disposition.
- [`admin_examples.ipynb`](./admin_examples.ipynb): environment-wide metadata and
  administrator-style configuration under `sasvi.admin`, including entity types,
  reference lists, stored GeoJSON shapes, search synonyms, and full-solution
  configuration export with `sasvi.admin.config`, and search indexing.
- [`bulk_examples.ipynb`](./bulk_examples.ipynb): bulk document and relationship-
  link upsert on `sasvi.documents`, and a scoped index job.
- [`custom_endpoints/custom_endpoints_cascading_data.ipynb`](./custom_endpoints/custom_endpoints_cascading_data.ipynb):
  low-level `sasvi.custom` example for cascading reference-data create, read/print,
  update and delete requests.
- [`custom_endpoints/custom_endpoints_entity_fields.ipynb`](./custom_endpoints/custom_endpoints_entity_fields.ipynb):
  low-level `sasvi.custom` example for adding and verifying an entity-type
  attribute through the undocumented `storedObjects` admin endpoint.
- [`search_examples.ipynb`](./search_examples.ipynb): handwritten search helpers
  including search, facets, previews, graph, paths, pattern and geo search.
- [`workflows_examples.ipynb`](./workflows_examples.ipynb): workflow and task
  examples: start a process, suspend and resume it, then assign, claim and complete its
  first task.
- [`sas_studio_example.py`](./sas_studio_example.py): the script the
  [SAS Viya Python guide](../website/docs/Guides/sas-viya-python.md) runs inside SAS
  Studio, where the session's own token and service URL replace the `.env` setup below.

## Running the notebooks

Each notebook builds its client with `SVIClient.from_env()`, which reads `SASVI_BASE_URL`
and one set of credentials: `SASVI_USERNAME` and `SASVI_PASSWORD`, `SASVI_CLIENT_ID` and
`SASVI_CLIENT_SECRET`, or `SASVI_ACCESS_TOKEN`. TLS verification stays on. For a tenant
with a self-signed certificate, set `SASVI_VERIFY_SSL` to the path of its CA bundle, or to
`false` on a test tenant only. Each notebook loads a `.env` file from the repository root
with `python-dotenv` when there is one.

Neither `python-dotenv` nor Jupyter
is a dependency of `sasvi`, so install all three:

```bash
pip install sasvi python-dotenv jupyter
```

Set the variables in your shell, or put them in `.env` at the repository root (it is
git-ignored), then start Jupyter from the `examples/` directory.

The notebooks are meant to be run cell by cell. Only `search_examples.ipynb` is read-only.
Every other notebook writes as you go, so run them against a test tenant. They read existing
data but change only objects they create, and their last section deletes those objects. A
few writes cannot be undone:

- `alerts_examples.ipynb` leaves its alert on the tenant, closed, because alerts cannot be
  deleted.
- `admin_examples.ipynb` creates a reference list, which the API can only archive, not delete.
- `custom_endpoints/custom_endpoints_entity_fields.ipynb` adds a field to an entity type for
  good.

If you stop a notebook before its last section, delete what it created in Visual Investigator.

Companion documentation pages live under [`website/docs/Guides/Examples/`](../website/docs/Guides/Examples/Alert-Creation-Notebook.mdx).
