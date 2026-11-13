# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""``Document.location_items/time_items/time_location_items`` have native async twins.

The sync readers fetch the entity type from the Data Hub and the search type
from SAND, then parse the configured events. The async twins await both reads
through the injected ``EntityEventMetadataProvider`` and must answer the same
items from the same two requests.
"""

from __future__ import annotations

import threading
from typing import Any, cast

import httpx2
import pytest

from sasvi import SVIClient, SVIConfig
from sasvi.admin import EntityEventItem, EntityEventMetadataProvider
from sasvi.auth import StaticTokenProvider
from sasvi.documents import DocumentCollection
from sasvi.errors import DocumentOperationError
from tests import shared_loop
from tests.test_insights import FakeDatahubAPI

MODES = ["sync", "async"]
METHODS = ["location_items", "time_items", "time_location_items"]

_SEARCH_TYPE = {
    "name": "person",
    "config": {
        "events": [
            {
                "root": "/",
                "fields": {"longitude": "lon", "latitude": "lat"},
                "requiredFields": ["lat", "lon"],
            },
            {"root": "/sighting", "fields": {"pointTimestamp": "seen_at"}},
            {"root": "/", "fields": {"geoJson": "shape", "pointTimestamp": "seen_at"}},
            {"root": "/", "fields": {"label": "neither time nor place"}},
        ]
    },
}


class _Tenant:
    def __init__(self, *, entity_type_status: int = 200, search_type_status: int = 200) -> None:
        self.entity_type_status = entity_type_status
        self.search_type_status = search_type_status
        self.requests: list[str] = []
        self.threads: list[int] = []

    def handler(self, request: httpx2.Request) -> httpx2.Response:
        self.threads.append(threading.get_ident())
        path = request.url.path
        if path == "/svi-datahub/documents/person/p1":
            return httpx2.Response(
                200, json={"id": "p1", "objectTypeName": "person", "fieldValues": {}}
            )
        self.requests.append(f"{request.method} {path}")
        if path == "/svi-datahub/admin/storedObjects":
            if self.entity_type_status != 200:
                return httpx2.Response(self.entity_type_status, json={"message": "no such type"})
            return httpx2.Response(200, json={"name": "person", "type": "MANAGED", "fields": []})
        if path == "/svi-sand/admin/config/types/person":
            if self.search_type_status != 200:
                return httpx2.Response(self.search_type_status, json={"message": "no search type"})
            return httpx2.Response(200, json=_SEARCH_TYPE, headers={"ETag": '"1"'})
        return httpx2.Response(404, json={"message": f"unrouted {path}"})

    def client(self) -> SVIClient:
        transport = httpx2.MockTransport(self.handler)
        config = SVIConfig(
            base_url="https://viya.example.test",
            max_retries=0,
            sync_httpx_args={"transport": transport},
            async_httpx_args={"transport": transport},
        )
        return SVIClient(config=config, auth=StaticTokenProvider("fictional-token"))


def _items(document: Any, mode: str, method: str) -> list[EntityEventItem]:
    if mode == "sync":
        return cast(list[EntityEventItem], getattr(document, method)())
    return cast(list[EntityEventItem], shared_loop.run(getattr(document, f"{method}_async")()))


@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize("method", METHODS)
def test_each_reader_answers_its_kind_from_two_requests(mode: str, method: str) -> None:
    tenant = _Tenant()
    with tenant.client() as client:
        document = client.documents.get(entity_type_name="person", document_id="p1")
        assert document is not None
        items = _items(document, mode, method)

    assert [item.kind for item in items] == [method.removesuffix("_items")]
    assert tenant.requests == [
        "GET /svi-datahub/admin/storedObjects",
        "GET /svi-sand/admin/config/types/person",
    ]


@pytest.mark.parametrize("mode", MODES)
def test_the_async_items_match_the_sync_items(mode: str) -> None:
    tenant = _Tenant()
    with tenant.client() as client:
        document = client.documents.get(entity_type_name="person", document_id="p1")
        assert document is not None
        results = {method: _items(document, mode, method) for method in METHODS}

    (location,) = results["location_items"]
    assert location.required_fields == ("lat", "lon")
    assert location.is_child_based is False
    (time,) = results["time_items"]
    assert time.fields.point_timestamp == "seen_at"
    assert time.is_child_based is True
    assert time.child_entity_name == "sighting"
    (both,) = results["time_location_items"]
    assert both.fields.geo_json == "shape"


@pytest.mark.parametrize("mode", MODES)
def test_an_unknown_entity_type_has_no_items_and_reads_no_search_type(mode: str) -> None:
    tenant = _Tenant(entity_type_status=404)
    with tenant.client() as client:
        document = client.documents.get(entity_type_name="person", document_id="p1")
        assert document is not None
        assert _items(document, mode, "location_items") == []

    assert tenant.requests == ["GET /svi-datahub/admin/storedObjects"]


@pytest.mark.parametrize("mode", MODES)
def test_a_type_without_a_search_type_has_no_items(mode: str) -> None:
    tenant = _Tenant(search_type_status=404)
    with tenant.client() as client:
        document = client.documents.get(entity_type_name="person", document_id="p1")
        assert document is not None
        assert _items(document, mode, "time_items") == []


@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize("method", METHODS)
def test_a_collection_without_the_provider_refuses_before_any_request(
    mode: str, method: str
) -> None:
    api = FakeDatahubAPI()
    document = DocumentCollection(datahub_api=cast(Any, api)).get(
        entity_type_name="alerts", document_id="alert-1"
    )
    assert document is not None
    before = list(api.calls)

    with pytest.raises(DocumentOperationError, match="requires entity metadata support"):
        _items(document, mode, method)

    assert api.calls == before


@pytest.mark.parametrize("method", METHODS)
def test_the_provider_without_sand_answers_nothing_in_both_modes(method: str) -> None:
    provider = EntityEventMetadataProvider()
    entity_type = {"name": "person"}

    assert getattr(provider, method)(entity_type) == []
    assert shared_loop.run(getattr(provider, f"{method}_async")(entity_type)) == []


def test_the_async_readers_send_on_the_event_loop_thread() -> None:
    tenant = _Tenant()
    with tenant.client() as client:
        document = client.documents.get(entity_type_name="person", document_id="p1")
        assert document is not None

        async def run() -> int:
            for method in METHODS:
                await getattr(document, f"{method}_async")()
            return threading.get_ident()

        tenant.threads.clear()
        loop_thread = shared_loop.run(run())

    assert tenant.threads and set(tenant.threads) == {loop_thread}
