# Examples

- [`documents_examples.ipynb`](./documents_examples.ipynb): document-centric
  usability examples, including comments, attachments, images, insights,
  workspaces, history, relationships, and child entities.
- [`insights_examples.ipynb`](./insights_examples.ipynb): typed insight cell
  examples for text, image, table, summary, map, timeline and network cells.
- [`workspaces_examples.ipynb`](./workspaces_examples.ipynb): workspace-centric
  usability examples for listing, reading, creating, styling, duplicating, and
  cleaning up workspace graphs.
- [`alerts_examples.ipynb`](./alerts_examples.ipynb): alert listing, alert actions,
  scenario-fired events, Python-native alert creation, and raw ingestion.
- [`admin_examples.ipynb`](./admin_examples.ipynb): environment-wide metadata and
  administrator-style configuration under `sasvi.admin`, including entity types,
  reference lists, stored GeoJSON shapes, search synonyms, and full-solution
  configuration export with `sasvi.admin.config`.
- [`bulk_examples.ipynb`](./bulk_examples.ipynb): bulk document and relationship-
  link upsert plus async-job submission on `sasvi.documents`.
- [`custom_endpoints/custom_endpoints_cascading_data.ipynb`](./custom_endpoints/custom_endpoints_cascading_data.ipynb):
  low-level `sasvi.custom` example for cascading reference-data create, read/print,
  and update requests.
- [`custom_endpoints/custom_endpoints_entity_fields.ipynb`](./custom_endpoints/custom_endpoints_entity_fields.ipynb):
  low-level `sasvi.custom` example for adding and verifying an entity-type
  attribute through the undocumented `storedObjects` admin endpoint.
- [`search_examples.ipynb`](./search_examples.ipynb): handwritten search helpers
  including search, graph, traversal, paths, related objects, and highlighting.
- [`workflows_examples.ipynb`](./workflows_examples.ipynb): workflow and task
  examples, including claim, assign, complete, and process start patterns.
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

The package is not on PyPI, and neither `python-dotenv` nor Jupyter
is a dependency of `sasvi`, so install all three from their sources:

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

Companion documentation pages live under [`website/docs/Guides/Examples/`](../website/docs/Guides/Examples/Alert-Creation-Notebook.mdx).
