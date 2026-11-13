# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Item-level semantics of a bound reference list, checked on the wire.

``append``, ``upsert`` and ``remove`` had no ``_async`` twin, so an
async caller ran a GET and a whole-list PUT on the event-loop thread.
"""

from __future__ import annotations

import asyncio
import json
from collections.abc import Callable
from typing import Any

import httpx2
import pytest

import sasvi
from sasvi.auth import StaticTokenProvider

_LIST: dict[str, Any] = {
    "id": 7,
    "name": "colors",
    "label": "Colors",
    "archived": False,
    "maxCodeLength": 10,
    "alphabeticalSort": False,
    "items": [
        {"id": 1, "code": "R", "label": "Red", "archived": False, "displayIndex": 0},
        {"id": 2, "code": "G", "label": "Green", "archived": False, "displayIndex": 1},
        {"id": 3, "code": "B", "label": "Blue", "archived": False, "displayIndex": 2},
        {"id": 4, "code": "OLD", "label": "Deprecated", "archived": True, "displayIndex": 3},
    ],
}


class _Tenant:
    """Serves one list with an ETag and records every PUT body."""

    def __init__(self, items: list[dict[str, Any]] | None = None) -> None:
        self.state = {**_LIST, "items": list(_LIST["items"] if items is None else items)}
        self.puts: list[dict[str, Any]] = []

    def __call__(self, request: httpx2.Request) -> httpx2.Response:
        if request.method == "GET":
            return httpx2.Response(200, json=self.state, headers={"ETag": '"v1"'})
        if request.method == "PUT":
            body = json.loads(request.content)
            self.puts.append(body)
            self.state = body
            return httpx2.Response(200, json=body, headers={"ETag": '"v2"'})
        return httpx2.Response(404)

    def sent(self, *keys: str) -> list[tuple[Any, ...]]:
        """Return ``keys`` of every item in the last PUT body, in order."""
        return [tuple(item.get(key) for key in keys) for item in self.puts[-1]["items"]]


def _sync_client_must_not_be_used(request: httpx2.Request) -> httpx2.Response:
    raise AssertionError(f"the sync client sent {request.method} {request.url.path}")


def _client(
    tenant: _Tenant,
    *,
    sync_transport: Callable[[httpx2.Request], httpx2.Response] | None = None,
) -> sasvi.SVIClient:
    return sasvi.SVIClient(
        config=sasvi.SVIConfig(
            base_url="https://viya.example.test",
            max_retries=0,
            sync_httpx_args={"transport": httpx2.MockTransport(sync_transport or tenant)},
            async_httpx_args={"transport": httpx2.MockTransport(tenant)},
        ),
        auth=StaticTokenProvider("t"),
    )


_MUTATIONS: dict[str, tuple[Callable[[Any], Any], Callable[[Any], Any]]] = {
    "append": (
        lambda items: items.append({"code": "NEW", "label": "New"}),
        lambda items: items.append_async({"code": "NEW", "label": "New"}),
    ),
    "upsert": (
        lambda items: items.upsert({"code": "G", "label": "Green 2"}),
        lambda items: items.upsert_async({"code": "G", "label": "Green 2"}),
    ),
    "remove": (
        lambda items: items.remove(code="B"),
        lambda items: items.remove_async(code="B"),
    ),
}


@pytest.mark.parametrize("mutation", sorted(_MUTATIONS))
def test_async_item_mutators_send_what_the_sync_ones_send(mutation: str) -> None:
    """Each mutator has a native twin, and the twins put the same list."""
    run_sync, run_async = _MUTATIONS[mutation]

    sync_tenant = _Tenant()
    with _client(sync_tenant) as client:
        record = client.admin.reference_lists.get(name="colors")
        assert record is not None
        run_sync(record.items)

    async_tenant = _Tenant()

    async def run() -> None:
        # The sync transport raises, so a GET or PUT that bypassed the async
        # client would fail the test instead of blocking the loop unnoticed.
        async with _client(async_tenant, sync_transport=_sync_client_must_not_be_used) as client:
            record = await client.admin.reference_lists.get_async(name="colors")
            assert record is not None
            await run_async(record.items)

    asyncio.run(run())
    assert len(async_tenant.puts) == 1
    assert async_tenant.puts == sync_tenant.puts


# -- Archived items and in-place replacement --------------------------


def test_a_retired_code_no_longer_validates_or_appears_in_the_lookup() -> None:
    """``items.remove`` archives on the server, so the code must not count as valid."""
    with _client(_Tenant()) as client:
        record = client.admin.reference_lists.get(name="colors")
        assert record is not None

        assert record.validate_values(["OLD"], by="code").valid is False
        assert "OLD" not in record.to_lookup(by="code")
        assert "Deprecated" not in record.to_lookup(by="label")
        # Opt in to the old reading when archived values are wanted.
        assert record.validate_values(["OLD"], by="code", include_archived=True).valid is True
        assert record.to_lookup(by="code", include_archived=True)["OLD"] == "Deprecated"
        # item() still finds it and says so.
        found = record.item("OLD")
        assert found is not None and found.archived is True


def test_appending_a_retired_code_revives_the_archived_item_in_place() -> None:
    tenant = _Tenant()
    with _client(tenant) as client:
        record = client.admin.reference_lists.get(name="colors")
        assert record is not None
        record.items.append({"code": "OLD", "label": "Back"})
    assert tenant.sent("code", "id", "displayIndex", "archived", "label") == [
        ("R", 1, 0, False, "Red"),
        ("G", 2, 1, False, "Green"),
        ("B", 3, 2, False, "Blue"),
        ("OLD", 4, 3, False, "Back"),
    ]


def test_appending_a_new_code_still_appends() -> None:
    tenant = _Tenant()
    with _client(tenant) as client:
        record = client.admin.reference_lists.get(name="colors")
        assert record is not None
        record.items.append({"code": "NEW", "label": "New"})
    assert tenant.sent("code", "displayIndex") == [
        ("R", 0),
        ("G", 1),
        ("B", 2),
        ("OLD", 3),
        ("NEW", 4),
    ]


def test_upsert_keeps_the_replaced_items_place_id_and_display_index() -> None:
    """The input used to be appended with a colliding display index."""
    tenant = _Tenant()
    with _client(tenant) as client:
        record = client.admin.reference_lists.get(name="colors")
        assert record is not None
        record.items.upsert({"code": "G", "label": "Green 2"})
    sent = tenant.sent("code", "id", "displayIndex", "label")
    assert sent == [
        ("R", 1, 0, "Red"),
        ("G", 2, 1, "Green 2"),
        ("B", 3, 2, "Blue"),
        ("OLD", 4, 3, "Deprecated"),
    ]
    indexes = [index for _, _, index, _ in sent]
    assert len(set(indexes)) == len(indexes)


def test_upsert_lets_the_input_override_the_carried_identity() -> None:
    tenant = _Tenant()
    with _client(tenant) as client:
        record = client.admin.reference_lists.get(name="colors")
        assert record is not None
        record.items.upsert({"code": "G", "label": "Green 2", "display_index": 9})
    assert ("G", 9) in tenant.sent("code", "displayIndex")


def test_upsert_of_a_retired_code_revives_it_and_sends_one_entry() -> None:
    tenant = _Tenant()
    with _client(tenant) as client:
        record = client.admin.reference_lists.get(name="colors")
        assert record is not None
        record.items.upsert("OLD")
    sent = tenant.sent("code", "id", "archived")
    assert sent.count(("OLD", 4, False)) == 1
    assert sum(1 for code, _, _ in sent if code == "OLD") == 1


def test_async_twins_apply_the_same_item_semantics() -> None:
    tenant = _Tenant()

    async def run() -> None:
        async with _client(tenant, sync_transport=_sync_client_must_not_be_used) as client:
            record = await client.admin.reference_lists.get_async(name="colors")
            assert record is not None
            await record.items.append_async({"code": "OLD", "label": "Back"})
            await record.items.upsert_async({"code": "G", "label": "Green 2"})

    asyncio.run(run())
    assert tenant.sent("code", "id", "displayIndex", "archived", "label") == [
        ("R", 1, 0, False, "Red"),
        ("G", 2, 1, False, "Green 2"),
        ("B", 3, 2, False, "Blue"),
        ("OLD", 4, 3, False, "Back"),
    ]


def test_validate_values_by_label_documents_the_duplicate_label_error() -> None:
    """C7-7: the raise through ``to_lookup`` is part of the contract and the docstring."""
    from sasvi.errors import AdminOperationError

    items = [
        *_LIST["items"],
        {"id": 5, "code": "DUP", "label": "Blue", "archived": False, "displayIndex": 4},
    ]
    with _client(_Tenant(items)) as client:
        record = client.admin.reference_lists.get(name="colors")
        assert record is not None
        with pytest.raises(AdminOperationError, match="duplicate label"):
            record.validate_values(["Red"], by="label")
    assert "AdminOperationError" in (record.validate_values.__doc__ or "")
