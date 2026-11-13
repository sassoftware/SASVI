# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import pytest

from sasvi._entity_metadata import entity_type_fields, serialize_field_values
from tests.perf.support import (
    build_client_with_mocked_generated_clients,
    build_entity_type,
    build_notesheet,
    build_search_request,
    build_serialize_field_values_input,
    build_table_cell,
    cell_payload,
    normalize_insight_cell_payload,
    run_benchmark,
    sheet_payload,
)

pytestmark = [pytest.mark.perf, pytest.mark.perf_micro]


@pytest.mark.parametrize(
    ("perf_id", "count"),
    [
        ("micro.serialize_field_values.medium", 24),
        ("micro.serialize_field_values.large", 96),
    ],
)
def test_serialize_field_values(benchmark, perf_id: str, count: int) -> None:
    values, field_infos = build_serialize_field_values_input(count)
    run_benchmark(
        benchmark,
        perf_id=perf_id,
        suite="micro",
        func=lambda: serialize_field_values(values, field_infos=field_infos),
        rounds=50,
        iterations=100,
        warmup_rounds=3,
    )


@pytest.mark.parametrize(
    ("perf_id", "count"),
    [
        ("micro.entity_type_fields.medium", 32),
        ("micro.entity_type_fields.large", 128),
    ],
)
def test_entity_type_fields(benchmark, perf_id: str, count: int) -> None:
    entity_type = build_entity_type(count)
    run_benchmark(
        benchmark,
        perf_id=perf_id,
        suite="micro",
        func=lambda: entity_type_fields(entity_type),
        rounds=50,
        iterations=100,
        warmup_rounds=3,
    )


def test_search_request_payload_complex(benchmark) -> None:
    run_benchmark(
        benchmark,
        perf_id="micro.search_request_payload.complex",
        suite="micro",
        func=build_search_request,
        rounds=40,
        iterations=40,
        warmup_rounds=2,
    )


def test_normalize_insight_cell_payload_table(benchmark) -> None:
    cell = build_table_cell()
    run_benchmark(
        benchmark,
        perf_id="micro.normalize_insight_cell_payload.table",
        suite="micro",
        func=lambda: normalize_insight_cell_payload(cell),
        rounds=40,
        iterations=50,
        warmup_rounds=2,
    )


def test_cell_payload_table(benchmark) -> None:
    cell = build_table_cell()
    run_benchmark(
        benchmark,
        perf_id="micro.documents.cell_payload.table",
        suite="micro",
        func=lambda: cell_payload(cell),
        rounds=40,
        iterations=50,
        warmup_rounds=2,
    )


def test_sheet_payload_notesheet(benchmark) -> None:
    notesheet = build_notesheet()
    run_benchmark(
        benchmark,
        perf_id="micro.documents.sheet_payload.notesheet",
        suite="micro",
        func=lambda: sheet_payload(notesheet),
        rounds=40,
        iterations=25,
        warmup_rounds=2,
    )


def test_client_bootstrap(benchmark, monkeypatch: pytest.MonkeyPatch) -> None:
    build_and_close = build_client_with_mocked_generated_clients(monkeypatch)
    run_benchmark(
        benchmark,
        perf_id="micro.client.bootstrap",
        suite="micro",
        func=build_and_close,
        rounds=20,
        iterations=5,
        warmup_rounds=1,
    )
