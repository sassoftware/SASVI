# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""The opt-in suites still execute, checked by the suite that always runs.

`tests/perf/support.py` called `.term()`, `.terms()`, `.range()` and
`.date_range()` on the search builder. Those live on `F` and compose through
`.filter()`; `Search` has never had them. The benchmark therefore raised
`AttributeError` from the initial commit, and `tools.perf_check` -- step 2 of
the release acceptance in `website/docs/Contributing/Maintenance.md` -- could not pass.

Nobody saw it because `tests/perf` is marked `perf_micro`, which the gate
deselects. That is the failure mode: code excluded from the gate rots, and the
first person to notice is whoever is trying to cut a release.

These are cheap smoke checks, not benchmarks. They call each builder once and
assert it produced something, so a signature drift fails in the gate rather
than at release time.
"""

from __future__ import annotations

import pytest


def test_the_perf_search_builder_still_matches_the_search_api() -> None:
    """The most complex perf fixture, executed once."""
    from tests.perf.support import build_search_request

    request = build_search_request()
    payload = request.to_dict()

    assert payload.get("query"), "the perf fixture stopped producing a query"
    assert payload.get("visualizations"), "the perf fixture stopped producing a visualization"


def test_the_perf_entity_type_builder_still_runs() -> None:
    """Entity-type fixtures drift with the generated models."""
    from tests.perf.support import build_entity_type

    entity_type = build_entity_type(50)
    assert entity_type.name == "investigation"
    assert entity_type.fields is not None


def test_the_perf_insight_cell_builder_still_runs() -> None:
    """Insight-cell fixtures drift with the insight models."""
    from tests.perf.support import build_table_cell

    assert build_table_cell() is not None


def test_the_remaining_perf_builders_still_run() -> None:
    """The rest of the fixtures, executed once each."""
    from tests.perf.support import build_notesheet, build_serialize_field_values_input

    assert build_serialize_field_values_input(10) is not None
    assert build_notesheet() is not None


def test_every_perf_support_builder_is_covered_here() -> None:
    """A new fixture must be smoke-checked, or it rots the same way."""
    import inspect

    from tests.perf import support

    builders = {
        name
        for name, value in vars(support).items()
        if name.startswith("build_") and inspect.isfunction(value)
    }
    covered = {
        "build_search_request",
        "build_entity_type",
        "build_table_cell",
        "build_notesheet",
        "build_serialize_field_values_input",
        # Needs a monkeypatch fixture, and is exercised by the perf run itself.
        "build_client_with_mocked_generated_clients",
    }
    uncovered = sorted(builders - covered)
    assert not uncovered, (
        "these perf fixtures are not executed by any gate-run test, so a "
        f"signature drift would only surface at release time: {uncovered}"
    )


def test_the_live_suite_still_imports() -> None:
    """`tests/live` is deselected offline; an import error must not wait for a tenant."""
    import importlib
    import pathlib

    live = pathlib.Path(__file__).resolve().parent / "live"
    modules = sorted(path.stem for path in live.glob("test_*.py"))
    assert modules, "found no live test modules to check"

    for name in modules:
        try:
            importlib.import_module(f"tests.live.{name}")
        except Exception as exc:  # noqa: BLE001 - the point is to report any of them
            pytest.fail(f"tests/live/{name}.py does not import: {type(exc).__name__}: {exc}")
