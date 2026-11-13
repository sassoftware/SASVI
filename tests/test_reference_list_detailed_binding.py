# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""The reference-list layer reads body and ETag from one detailed response.

``_fetch_reference_list`` and ``_create_from_model`` fell back to the
plain binding when the API had no ``_detailed`` method, which only test fakes
lacked. The fallback dropped the ETag without a log line (the shape).
"""

from __future__ import annotations

import ast
import asyncio
from pathlib import Path
from typing import Any, cast

import pytest

from sasvi._generated.datahub.models.reference_list import ReferenceList
from sasvi.reference_lists.service import ReferenceListRecord, ReferenceListsService

_SERVICE = (
    Path(__file__).resolve().parent.parent / "src" / "sasvi" / "reference_lists" / "service.py"
)


class _PlainOnlyAPI:
    """An API namespace with the plain bindings and none of the detailed ones."""

    def __init__(self) -> None:
        self.plain_calls = 0
        self.snapshot = ReferenceList(
            name="Priority", archived=False, max_code_length=10, alphabetical_sort=True, id=7
        )

    def get_reference_list_or_lists(self, **kwargs: Any) -> ReferenceList:
        self.plain_calls += 1
        return self.snapshot

    async def get_reference_list_or_lists_async(self, **kwargs: Any) -> ReferenceList:
        self.plain_calls += 1
        return self.snapshot

    def create_reference_list(self, **kwargs: Any) -> ReferenceList:
        self.plain_calls += 1
        return self.snapshot


@pytest.mark.parametrize("call", ["get", "get_async", "refresh", "refresh_async", "create"])
def test_a_namespace_without_the_detailed_binding_is_refused_not_worked_around(call: str) -> None:
    api = _PlainOnlyAPI()
    service = ReferenceListsService(datahub_api=cast(Any, api))
    record = ReferenceListRecord(datahub_api=cast(Any, api), name="Priority")
    with pytest.raises(AttributeError, match="_detailed"):
        if call == "get":
            service.get(name="Priority")
        elif call == "get_async":
            asyncio.run(service.get_async(name="Priority"))
        elif call == "refresh":
            record.refresh()
        elif call == "refresh_async":
            asyncio.run(record.refresh_async())
        else:
            service.create(name="Priority")
    assert api.plain_calls == 0


def test_the_service_has_no_getattr_fallback_to_a_plain_binding() -> None:
    """A fallback branch that only fakes exercised must not come back."""
    tree = ast.parse(_SERVICE.read_text(encoding="utf-8"))
    fallbacks = [
        node.lineno
        for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id == "getattr"
        and any(
            isinstance(arg, ast.Constant)
            and isinstance(arg.value, str)
            and arg.value.endswith(("_detailed", "_detailed_async"))
            for arg in node.args
        )
    ]
    assert fallbacks == []


# -- A listing that answers one bare ReferenceList ----------------------


def _bare_listing_client(wire: list[tuple[str, str | None]]) -> Any:
    import json

    import httpx2

    import sasvi
    from sasvi.auth import StaticTokenProvider

    body = {
        "id": 7,
        "name": "colors",
        "label": "Colors",
        "archived": False,
        "maxCodeLength": 10,
        "alphabeticalSort": False,
        "items": [{"id": 1, "code": "R", "label": "Red", "archived": False, "displayIndex": 0}],
    }

    def handler(request: httpx2.Request) -> httpx2.Response:
        wire.append((request.method, request.headers.get("If-Match")))
        if request.method == "GET":
            # The listing and the by-name read both answer the bare list.
            return httpx2.Response(200, json=body, headers={"ETag": '"v1"'})
        if request.method == "PUT":
            return httpx2.Response(200, json=json.loads(request.content), headers={"ETag": '"v2"'})
        return httpx2.Response(404)

    transport = httpx2.MockTransport(handler)
    return sasvi.SVIClient(
        config=sasvi.SVIConfig(
            base_url="https://viya.example.test",
            max_retries=0,
            sync_httpx_args={"transport": transport},
            async_httpx_args={"transport": transport},
        ),
        auth=StaticTokenProvider("t"),
    )


@pytest.mark.parametrize("mode", ["sync", "async"])
def test_a_record_from_a_bare_listing_writes_with_if_match(
    mode: str, caplog: pytest.LogCaptureFixture
) -> None:
    import logging

    wire: list[tuple[str, str | None]] = []
    with _bare_listing_client(wire) as client, caplog.at_level(logging.WARNING, logger="sasvi"):
        if mode == "sync":
            (record,) = client.admin.reference_lists.list()
            record.items.append({"code": "G", "label": "Green"})
        else:

            async def run() -> None:
                (record,) = await client.admin.reference_lists.list_async()
                await record.items.append_async({"code": "G", "label": "Green"})

            asyncio.run(run())
    # The listing GET, then one by-name GET that brings body and ETag together,
    # then the guarded PUT.
    assert wire == [("GET", None), ("GET", None), ("PUT", '"v1"')]
    assert not any("If-Match" in message for message in caplog.messages), caplog.messages


# -- create_async is native ---------------------------------------------


def test_create_async_runs_on_the_async_client_and_guards_the_first_write() -> None:
    """The async guide listed ``ReferenceListItemsManager.list_async`` as the module's
    thread bridge; the bridge was ``ReferenceListsService.create_async``, a write.
    """
    import json

    import httpx2

    import sasvi
    from sasvi.auth import StaticTokenProvider

    wire: list[tuple[str, str | None]] = []

    def async_handler(request: httpx2.Request) -> httpx2.Response:
        wire.append((request.method, request.headers.get("If-Match")))
        body = json.loads(request.content)
        body["id"] = 7
        status = 201 if request.method == "POST" else 200
        return httpx2.Response(status, json=body, headers={"ETag": '"v1"'})

    def sync_handler(request: httpx2.Request) -> httpx2.Response:
        raise AssertionError(f"the sync client sent {request.method} {request.url.path}")

    client = sasvi.SVIClient(
        config=sasvi.SVIConfig(
            base_url="https://viya.example.test",
            max_retries=0,
            sync_httpx_args={"transport": httpx2.MockTransport(sync_handler)},
            async_httpx_args={"transport": httpx2.MockTransport(async_handler)},
        ),
        auth=StaticTokenProvider("t"),
    )

    async def run() -> None:
        async with client:
            record = await client.admin.reference_lists.create_async(
                name="colors", items=[{"code": "R", "label": "Red"}]
            )
            await record.items.append_async({"code": "G", "label": "Green"})

    asyncio.run(run())
    assert wire == [("POST", None), ("PUT", '"v1"')]
    assert "asyncio.to_thread" not in _SERVICE.read_text(encoding="utf-8")
