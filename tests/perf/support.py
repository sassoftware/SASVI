# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import datetime as dt
from decimal import Decimal
from types import SimpleNamespace
from typing import Any, cast

from sasvi import SVIConfig
from sasvi._client import SERVICE_DEFINITIONS, SVIClient
from sasvi._entity_metadata import EntityFieldInfo
from sasvi._generated.datahub.models.data_field_data_type import DataFieldDataType
from sasvi._generated.datahub.models.entity_type import EntityType
from sasvi._generated.datahub.models.entity_type_field import EntityTypeField
from sasvi._generated.sand.models.search_request import SearchRequest
from sasvi.auth import StaticTokenProvider
from sasvi.documents._payloads import _cell_payload as cell_payload
from sasvi.documents._payloads import _sheet_payload as sheet_payload
from sasvi.insights.models import InsightCell, InsightCreate, normalize_insight_cell_payload
from sasvi.search import F, Search, SearchVisualization


def run_benchmark(
    benchmark: Any,
    *,
    perf_id: str,
    suite: str,
    func: Any,
    rounds: int,
    iterations: int,
    warmup_rounds: int = 1,
    setup: Any | None = None,
    teardown: Any | None = None,
) -> None:
    benchmark.extra_info["perf_id"] = perf_id
    benchmark.extra_info["suite"] = suite
    benchmark.pedantic(
        func,
        rounds=rounds,
        iterations=iterations,
        warmup_rounds=warmup_rounds,
        setup=setup,
        teardown=teardown,
    )


def build_serialize_field_values_input(
    count: int,
) -> tuple[dict[str, Any], dict[str, EntityFieldInfo]]:
    values: dict[str, Any] = {}
    field_infos: dict[str, EntityFieldInfo] = {}
    data_types: tuple[DataFieldDataType, ...] = (
        "STRING",
        "INTEGER",
        "NUMERIC",
        "BOOLEAN",
        "DATE",
        "TIMESTAMP",
    )
    for index in range(count):
        name = f"field_{index}"
        data_type = data_types[index % len(data_types)]
        if data_type == "STRING":
            value: Any = f"value-{index}"
        elif data_type == "INTEGER":
            value = index
        elif data_type == "NUMERIC":
            value = Decimal(f"{index}.5")
        elif data_type == "BOOLEAN":
            value = index % 2 == 0
        elif data_type == "DATE":
            value = dt.date(2025, 1, (index % 28) + 1)
        else:
            value = dt.datetime(2025, 1, (index % 28) + 1, 12, index % 60)
        values[name] = value
        field_infos[name] = EntityFieldInfo(name=name, data_type=data_type)
    return values, field_infos


def build_entity_type(count: int) -> EntityType:
    data_types: tuple[DataFieldDataType, ...] = ("STRING", "INTEGER", "NUMERIC", "BOOLEAN")
    fields: list[EntityTypeField] = []
    for index in range(count):
        fields.append(
            EntityTypeField(
                name=f"field_{index}",
                label=f"Field {index}",
                data_type=data_types[index % len(data_types)],
                read_only=index % 11 == 0,
                system_reserved=index % 17 == 0,
                allow_multiple_selections=index % 5 == 0,
            )
        )
    return EntityType(name="investigation", label="Investigation", fields=fields)


def build_search_request() -> SearchRequest:
    search = Search(
        sand_api=cast(Any, SimpleNamespace()),
        documents=cast(Any, SimpleNamespace()),
        alerts=cast(Any, SimpleNamespace()),
    )
    # This called .term(), .terms(), .range() and .date_range() on the
    # builder. Those live on `F` and compose through .filter(); `Search` has
    # never had them, so this benchmark raised AttributeError from the initial
    # commit and `tools.perf_check` -- step 2 of the documented release
    # acceptance -- could not pass. tests/perf is opt-in and marked
    # `perf_micro`, so the gate deselects it and nobody saw.
    search = (
        search
        .text("+status:open +(fraud OR risk)")
        .filter(F.term("status", "OPEN"))
        .filter(F.terms("queue_id", ["triage", "review", "watch"]))
        .filter(F.range("curr_score_val", gte=50, lte=900))
        .filter(
            F.date_range(
                "created_dttm",
                gte=dt.date(2024, 1, 1),
                lte=dt.date(2024, 12, 31),
                accuracy="day",
            )
        )
        .types("investigation")
        .fields("title", "status", "curr_score_val", entity_name="investigation")
    )
    payload = search._clauses().search_request_payload(  # noqa: SLF001
        [
            SearchVisualization.summary(
                start=1,
                limit=25,
                fields=search._fields,  # noqa: SLF001
                order=search._order,  # noqa: SLF001
            )
        ]
    )
    return SearchRequest.from_dict(payload)


def build_table_cell() -> Any:
    return InsightCell.table(
        title="Perf Table",
        row=1,
        position=1,
        height=4,
        width=6,
        result={
            "tableResults": {
                "hits": {"hitCount": 2},
                "columns": [
                    {"field": "title", "label": "Title"},
                    {"field": "status", "label": "Status"},
                ],
                "rows": [
                    {"cells": [{"value": "Alert 1"}, {"value": "Open"}]},
                    {"cells": [{"value": "Alert 2"}, {"value": "Closed"}]},
                ],
            }
        },
    )


def build_notesheet() -> InsightCreate:
    cell = build_table_cell()
    return InsightCreate(
        name="Perf Notesheet",
        cells=[cell, cell],
        uxState={"selectedCellId": "cell-1"},
    )


def build_client_with_mocked_generated_clients(monkeypatch: Any) -> Any:
    import httpx2

    from sasvi import _client as client_module

    transport = httpx2.MockTransport(lambda request: httpx2.Response(200, json={}))

    class FakeGeneratedClient:
        def __init__(self) -> None:
            self.sync_client = httpx2.Client(
                transport=transport, base_url="https://viya.example.test"
            )
            self.async_client = httpx2.AsyncClient(
                transport=transport,
                base_url="https://viya.example.test",
            )

        def get_httpx_client(self) -> httpx2.Client:
            return self.sync_client

        def get_async_httpx_client(self) -> httpx2.AsyncClient:
            return self.async_client

    def fake_build_generated_client(*_args: Any, **_kwargs: Any) -> FakeGeneratedClient:
        return FakeGeneratedClient()

    def fake_close_generated_client(generated_client: FakeGeneratedClient) -> None:
        generated_client.get_httpx_client().close()

    async def fake_aclose_generated_client(generated_client: FakeGeneratedClient) -> None:
        await generated_client.get_async_httpx_client().aclose()

    monkeypatch.setattr(client_module, "build_generated_client", fake_build_generated_client)
    monkeypatch.setattr(client_module, "close_generated_client", fake_close_generated_client)
    monkeypatch.setattr(client_module, "aclose_generated_client", fake_aclose_generated_client)

    config = SVIConfig(
        base_url="https://viya.example.test",
        service_urls={name: f"https://viya.example.test/{name}" for name in SERVICE_DEFINITIONS},
        retry_backoff_seconds=0.0,
        sync_httpx_args={"transport": transport},
        async_httpx_args={"transport": transport},
    )

    def build_and_close() -> None:
        client = SVIClient(config=config, auth=StaticTokenProvider("perf-token"))
        client.close()

    return build_and_close


__all__ = [
    "build_client_with_mocked_generated_clients",
    "build_entity_type",
    "build_notesheet",
    "build_search_request",
    "build_serialize_field_values_input",
    "build_table_cell",
    "cell_payload",
    "normalize_insight_cell_payload",
    "run_benchmark",
    "sheet_payload",
]
