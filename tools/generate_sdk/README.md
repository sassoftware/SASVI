# `tools/generate_sdk` — the codegen pipeline

Turns SAS's published OpenAPI specs into the generated clients and raw facades.
Run it as `python -m tools.generate_sdk` (all services), `--service alerts`
(one service), `--check` (drift detection, used by `tools.verify` and CI),
`--fetch` (download the pinned specs; `--force` re-downloads to detect an
upstream change), `--list-specs` (print the lock and local file state), or
`--list-patches` (print the post-generation patch inventory).

The spec files are not committed. `_specs.py` pins each by developer.sas.com
URL and SHA-256, and generation refuses any file that does not match.

The step-by-step **API version-update runbook** lives in
[`website/docs/Contributing/Api-Version-Updates.md`](../../website/docs/Contributing/Api-Version-Updates.md).

## Pipeline

```
developer.sas.com spec ── --fetch, SHA-256 check ──▶ [_fetch.py]
openapi_definitions/<service>-v<N>-openapi.yml     (gitignored; lock: SOURCES.md)
        │  require_verified, load_yaml             [_specs.py: SERVICE_SPECS]
        ▼
normalize_spec_document                            [_normalize.py]
  deterministic spec rewrites: drop x-sas-internal operations, fix weak
  operation ids, inject bearer auth, rewrite unsupported media types, …
        │  writes build/sdk_codegen/<mode>/<svc>/normalized.yml + config
        ▼
openapi-python-client (version pinned in pyproject) [_generator.py]
        ▼
run_patches over REGISTRY                          [_patches.py]
  post-generation fixes for known spec/generator defects. Each patch has an
  id (P-xx), a reason, and an upstream note. Failures are loud and tell you
  how to fix them — there are no silent skips.
        ▼
lazy models/__init__.py (PEP 562)                  [_lazy.py]
        ▼
operation index + facade rendering                 [_facade.py]
  facade aliases are named `_op_<operation module>` and bound to `_LazyOp`,
  so a facade imports no operation module until one is used
        ▼
sync to src/sasvi/_generated/<svc>/ and src/sasvi/api/<svc>.py
        +
spec-version manifest → src/sasvi/_generated/_manifest.py   [_manifest.py]

--check mode: regenerate into build/sdk_codegen/check/ and byte-compare
(sha256) against the committed trees                [_compare.py]
```

## Module map

| Module | Responsibility |
|---|---|
| `_specs.py` | `SERVICE_SPECS` registry and spec lock: file, version, URL, SHA-256, output dir, default path per service. **This is what you edit on a version bump.** |
| `_fetch.py` | Downloads the pinned specs, checks each against its SHA-256, and refuses unverified files before generation. |
| `_normalize.py` | Pre-generation spec rewrites (operate on the spec dict, never on generated files). |
| `_generator.py` | Invokes `openapi-python-client`, orchestrates one service build, syncs output. |
| `templates/` | `endpoint_module.py.jinja`: the generator's endpoint template plus two `sasvi-stream` blocks that add `stream()` / `stream_async()` to binary operations. `tests/test_generator_templates.py` fails when the upstream template changes; the re-sync steps are in `website/docs/Contributing/Maintenance.md`. |
| `_patches.py` | `REGISTRY` of post-generation patches + the loud-failure runner. |
| `_lazy.py` | Rewrites each generated `models/__init__.py` into a PEP 562 module that imports a model when it is named. |
| `_facade.py` | Builds `_operation_index.py` and renders the `src/sasvi/api/<service>.py` facades. |
| `_manifest.py` | Renders the spec-version manifest committed at `src/sasvi/_generated/_manifest.py`. |
| `_compare.py` | sha256 tree/file comparison for `--check`. |
| `_cli.py` / `__main__.py` | Argument parsing and the `main()` flow. |

## Invariants

- Regeneration is deterministic: same specs + same generator version ⇒ same bytes.
  The lock makes "same specs" checkable: a file with other bytes never reaches the generator.
- Never edit `src/sasvi/_generated/` or `src/sasvi/api/*.py` by hand — change the
  spec, the normalization, or a patch, then regenerate.
- Guarded by `tests/test_generation.py`, `tests/test_normalize.py`,
  `tests/test_patch_registry.py`, and the `--check` step in CI.
