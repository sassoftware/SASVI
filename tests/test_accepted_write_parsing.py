# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""An accepted write whose answer cannot be read says so.

Several raw-HTTP writes parsed the success body outside the malformed-response
guard. A body that decoded but did not fit the model raised a raw ``TypeError``
or ``ValueError``, or a plain operation error with no status, so the caller was
told nothing had been applied and resending duplicated the write.
"""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from typing import Any

import httpx2
import pytest

from sasvi import SVIClient
from sasvi.auth import StaticTokenProvider
from sasvi.errors import BulkRequestError, MalformedResponseError


def _client(handler: Callable[[httpx2.Request], httpx2.Response]) -> SVIClient:
    return SVIClient(
        base_url="https://viya.example.test",
        auth=StaticTokenProvider("token"),
        max_retries=0,
        sync_httpx_args={"transport": httpx2.MockTransport(handler)},
        async_httpx_args={"transport": httpx2.MockTransport(handler)},
    )


@pytest.mark.parametrize("body", [{}, {"items": [None]}, {"items": [1]}, [1]])
def test_an_unreadable_bulk_link_answer_is_an_uncertain_outcome(body: Any) -> None:
    client = _client(lambda request: httpx2.Response(200, json=body))
    with pytest.raises(BulkRequestError) as raised:
        client.documents.bulk_upsert_links([{"id": "link-2"}])
    assert raised.value.outcome_unknown is True
    assert isinstance(raised.value.__cause__, MalformedResponseError)


def _document_handler(created: Any) -> Callable[[httpx2.Request], httpx2.Response]:
    def handler(request: httpx2.Request) -> httpx2.Response:
        if request.method == "GET" and request.url.path.endswith("/admin/storedObjects"):
            return httpx2.Response(200, json={"name": "person", "type": "MANAGED", "fields": []})
        if request.method == "GET":
            return httpx2.Response(200, json={"name": "person", "type": "MANAGED", "fields": []})
        return httpx2.Response(201, json=created)

    return handler


_MALFORMED_CREATES = [
    {"objectTypeName": "person", "id": "p1", "fieldValues": [1]},
    {"document": None},
    {"document": [1]},
    {"objectTypeName": "person", "id": "p1", "validFrom": "not a date"},
]


@pytest.mark.parametrize("created", _MALFORMED_CREATES)
def test_an_unreadable_create_answer_is_malformed_with_its_status(created: Any) -> None:
    client = _client(_document_handler(created))
    with pytest.raises(MalformedResponseError) as raised:
        client.documents.create(entity_type_name="person", field_values={})
    assert raised.value.status_code == 201


def test_an_async_unreadable_create_answer_is_malformed_with_its_status() -> None:
    client = _client(_document_handler({"document": [1]}))

    async def run() -> None:
        await client.documents.create_async(entity_type_name="person", field_values={})

    with pytest.raises(MalformedResponseError) as raised:
        asyncio.run(run())
    assert raised.value.status_code == 201


@pytest.mark.parametrize("links", [1, [1], ["bad"]])
def test_an_unreadable_suppression_answer_is_malformed(links: Any) -> None:
    client = _client(
        lambda request: httpx2.Response(201, json={"items": [{"id": "s1", "links": links}]})
    )
    with pytest.raises(MalformedResponseError) as raised:
        client.admin.suppressed_scenarios.create(body={"scenarioId": "x"})
    assert raised.value.status_code == 201


@pytest.mark.parametrize(
    "content", [b"not json", b"[1]", b'{"items": [1]}', b'{"items": [{"version": "x"}]}']
)
def test_an_unreadable_synonym_answer_is_malformed_with_its_status(content: bytes) -> None:
    from sasvi.admin._synonyms import Synonym

    client = _client(lambda request: httpx2.Response(200, content=content))
    with pytest.raises(MalformedResponseError) as raised:
        client.admin.synonyms.replace([Synonym(terms=("car", "auto"))])
    assert raised.value.status_code == 200
