# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Request budgets of the calls the live performance suite times.

The final release audit's live benchmark showed ``entity_types.list`` four times
slower and the sheet writes 14-20 % slower than before the audit fixes. Counting
requests on the tenant showed the listing unchanged at one request (the gap was
tenant-side latency) and the sheet writes one request heavier on a tenant
without ETags. These tests pin both budgets offline.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from typing import Any

import httpx2
import pytest

import sasvi
from sasvi._generated.datahub.models.sheet import Sheet
from sasvi._generated.datahub.types import Response
from sasvi.auth import StaticTokenProvider
from tests import shared_loop
from tests.test_insights import FakeDatahubAPI, FakeHTTPXClient, client_document


def _client(handler: Callable[[httpx2.Request], httpx2.Response]) -> sasvi.SVIClient:
    config = sasvi.SVIConfig(
        base_url="https://viya.example.test",
        max_retries=0,
        sync_httpx_args={"transport": httpx2.MockTransport(handler)},
        async_httpx_args={"transport": httpx2.MockTransport(handler)},
    )
    return sasvi.SVIClient(config=config, auth=StaticTokenProvider("t"))


@pytest.mark.parametrize("mode", ["sync", "async"])
def test_entity_types_list_is_one_request(mode: str) -> None:
    """The listing and the names read from it cost one request, as before the audit."""
    seen: list[tuple[str, str]] = []
    items = [
        {"id": str(index), "name": f"type_{index}", "label": f"Type {index}", "fields": []}
        for index in range(5)
    ]

    def handler(request: httpx2.Request) -> httpx2.Response:
        seen.append((request.method, request.url.path))
        return httpx2.Response(200, json=items)

    with _client(handler) as client:
        service = client.admin.entity_types
        if mode == "sync":
            records = service.list(exclude_unauthorized=False)
        else:
            records = shared_loop.run(service.list_async(exclude_unauthorized=False))
        names = [record.name for record in records]

    assert names == [f"type_{index}" for index in range(5)]
    assert seen == [("GET", "/svi-datahub/admin/storedObjects/all")]


def _etagless_api(*, sheets: list[Sheet] | None = None) -> FakeDatahubAPI:
    api = FakeDatahubAPI(sheets=sheets, field_values={"title": "Before", "version": 7})
    no_etag = Response(status_code=200, content=b"", headers={}, parsed=None)
    api.headers_for_document_detailed = lambda **kwargs: no_etag  # type: ignore[assignment]

    async def no_etag_async(**kwargs: Any) -> Response[Any]:
        return no_etag

    api.headers_for_document_detailed_async = no_etag_async  # type: ignore[method-assign]
    return api


def _patch_headers(api: FakeDatahubAPI) -> list[dict[str, Any]]:
    inner = FakeHTTPXClient(api)
    sent: list[dict[str, Any]] = []

    class _Recording:
        def request(self, method: str, url: str, **kwargs: Any) -> Any:
            if method.lower() == "patch":
                sent.append(dict(kwargs.get("headers") or {}))
                # Marks the write: the fake builds its PATCH response from
                # get_document, which is not a request the SDK made.
                api.calls.append(("patch", {}))
            return inner.request(method, url, **kwargs)

    class _AsyncRecording:
        async def request(self, method: str, url: str, **kwargs: Any) -> Any:
            return _Recording().request(method, url, **kwargs)

    api._client = type(
        "GeneratedClient",
        (),
        {
            "raise_on_unexpected_status": False,
            "get_httpx_client": lambda _self: _Recording(),
            "get_async_httpx_client": lambda _self: _AsyncRecording(),
        },
    )()
    return sent


def _reads_under_lock(api: FakeDatahubAPI, mode: str = "sync") -> list[str]:
    # The async fakes record their own name, then delegate to the sync fake,
    # which records again; only the name of the path taken is counted.
    suffix = "_async" if mode == "async" else ""
    names = [name for name, _ in api.calls]
    window = names[names.index(f"create_document_lock{suffix}") : names.index("patch")]
    return [name for name in window if name in {f"get_document{suffix}", f"get_sheets{suffix}"}]


@pytest.mark.parametrize("mode", ["sync", "async"])
def test_sheet_write_without_etag_reads_the_document_once(
    mode: str, caplog: pytest.LogCaptureFixture
) -> None:
    """The sheets and the fallback version come from one read under the lock."""
    api = _etagless_api()
    sent = _patch_headers(api)
    document = client_document(api)
    # Another writer moves the document on after the handle was bound.
    api.field_values["version"] = 8
    api.calls.clear()

    with caplog.at_level(logging.WARNING):
        if mode == "sync":
            document.insights.create(name="Notes")
        else:
            shared_loop.run(document.insights.create_async(name="Notes"))

    suffix = "_async" if mode == "async" else ""
    assert _reads_under_lock(api, mode) == [f"get_document{suffix}"]
    assert [headers.get("If-Match") for headers in sent] == ["8"]
    assert not [r for r in caplog.records if "without a precondition" in r.message]


def test_sheet_write_reads_the_sheets_when_the_document_omits_them() -> None:
    """A document without a sheet array falls back to ``/sheets``."""
    from sasvi._generated.datahub.models.enriched_document import EnrichedDocument
    from sasvi._generated.datahub.types import UNSET

    existing = Sheet.from_dict({"id": 41, "type": "notesheet", "name": "Old", "cells": []})
    api = _etagless_api(sheets=[existing])
    _patch_headers(api)
    original = api.get_document
    stripped: list[bool] = []

    def without_sheets(**kwargs: Any) -> EnrichedDocument:
        document = original(**kwargs)
        if not stripped:
            stripped.append(True)
            document.sheets = UNSET
        return document

    api.get_document = without_sheets  # type: ignore[method-assign]
    document = client_document(api)
    api.calls.clear()
    stripped.clear()

    document.insights.create(name="Notes")

    assert _reads_under_lock(api) == ["get_document", "get_sheets"]
    assert stripped == [True]
