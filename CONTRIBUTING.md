# Contributing
Maintainers are accepting patches and contributions to this project.
Please note the following contribution guidelines, and see the [SAS Open Source Contributor Handbook](https://sassoftware.github.io/contributor-handbook.html) for additional guidance.

## Contributor Agreement
Contributors to this project must comply with the [Contributor Agreement](ContributorAgreement.txt).
This agreement permits the project maintainers to use and redistribute your contributions as part of the project.
You (or your employer) retain the copyright to your contribution.

## Code Reviews
All submissions, including submissions by project members, require review.
Maintainers use GitHub pull requests for this purpose.
Consult [GitHub Help](https://help.github.com/articles/about-pull-requests/) for more information about using pull requests.

## Update Documentation
Project documentation is stored in the `website` directory.
This project welcomes pull requests suggesting updates to this documentation.
See the documentation [README](./website/README.md) for details.

## Development environment

```bash
uv sync --frozen
.venv/bin/pre-commit install --hook-type pre-commit --hook-type pre-push
```

The hooks run the quick checks on each commit and the slower ones on each push.
[`website/docs/Contributing/Development-Workflow.md`](./website/docs/Contributing/Development-Workflow.md)
describes the branches and how a change reaches `main`.

## Before you change code

Read the package docs first:

- [`README.md`](./README.md) for the public package surface
- [`website/docs/Contributing/Architecture.md`](./website/docs/Contributing/Architecture.md) for system design
- [`website/docs/Contributing/Maintenance.md`](./website/docs/Contributing/Maintenance.md) for regeneration and release workflow

## Source of truth

- The OpenAPI specs are pinned by URL and SHA-256 in
  [`openapi_definitions/SOURCES.md`](./openapi_definitions/SOURCES.md) and
  downloaded with `python -m tools.generate_sdk --fetch`. They are not committed
- Generated code lives in [`src/sasvi/_generated`](./src/sasvi/_generated)
- Handwritten raw binding code lives in [`src/sasvi/api`](./src/sasvi/api)
- Handwritten feature modules live in [`src/sasvi`](./src/sasvi)

Do not edit generated code by hand.

## Source code headers

Every source file starts with the copyright and license header:

```
Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
SPDX-License-Identifier: Apache-2.0
```

The generator writes it into generated code, and `tools.verify` fails when a source file lacks it.
Add it to handwritten files with:

```bash
.venv/bin/python -m tools.check_source_headers --fix
```

## Common commands

Regenerate the SDK:

```bash
.venv/bin/python -m tools.generate_sdk
```

Check whether generated code is current:

```bash
.venv/bin/python -m tools.generate_sdk --check
```

## Testing

Run the full verification suite:

```bash
.venv/bin/python -m tools.verify
```

Run the non-live test suite with enforced coverage:

```bash
.venv/bin/python -m tools.coverage_check
```

Run the live smoke subset against the controlled tenant:

```bash
.venv/bin/python -m tools.live_run --smoke
```

Run the opt-in local performance suite and compare against checked-in baselines:

```bash
.venv/bin/python -m tools.perf_check --enforce-budgets
```

Run the opt-in live performance suite against the controlled tenant:

```bash
.venv/bin/python -m tools.live_perf --enforce-budgets
```

The live performance suite includes controlled read and write benchmarks and should only be run
against a dedicated writable tenant.

Run the full controlled-tenant live suite:

```bash
.venv/bin/python -m tools.live_run --tier 3
```

Live tests are tier-gated: every test carries a `live_read`, `live_data`, or
`live_config` marker, and the session tier caps what may run. `tools.live_run --tier`
takes `1`, `2` or `3`; the `SASVI_TEST_TIER` variable also accepts the words
`read`, `data` and `config`. The default is tier 2. The `sdt_` fixture namespace the suite depends on is
declared in `tests/live_fixtures/manifest.yaml`. Tier 2 sessions verify it and
tier 3 sessions provision it (see
[`website/docs/Contributing/Maintenance.md`](./website/docs/Contributing/Maintenance.md)).

Measure live-suite coverage without enforcing a live coverage gate:

```bash
.venv/bin/python -m tools.live_coverage_check
```

## Contribution workflow

1. Make source-of-truth changes in the correct layer.
2. Regenerate the SDK if the OpenAPI specs or generator changed.
3. Update docs and examples for user-visible behavior changes, especially when the
   `client.api.*` or feature-module surface changes.
4. Run the full verification suite.
5. Review generated churn before opening a pull request.
6. Sign off every commit in your pull request, and note any AI assistance, as the
   [Contributor Agreement](ContributorAgreement.txt) requires. `git commit -s` adds the
   sign-off line. You add these lines yourself, including on a commit a coding
   agent prepared: it needs your `Signed-off-by` and, where it applies, the
   `Assisted-by:` or `Generated-by:` line.

## CI

CI runs [`tools/verify.py`](./tools/verify.py) on Python 3.11 through 3.14 via
[`.github/workflows/ci.yml`](./.github/workflows/ci.yml). A pull request that changes only
`examples/` and `website/` runs the docs build and the notebook and docs tests instead;
[`tools/change_scope.py`](./tools/change_scope.py) decides. Every push to `main` runs
everything.

## Releases

Releases publish from the `release` workflow
([`.github/workflows/release.yml`](./.github/workflows/release.yml)) when a maintainer pushes a
`v<version>` tag on `main`: TestPyPI first, then PyPI once the TestPyPI install passes.
For release steps, version updates, and validation expectations, use [`website/docs/Contributing/Maintenance.md`](./website/docs/Contributing/Maintenance.md).
