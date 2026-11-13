# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""A reference-list record never resends a change the server did not accept.

``update_metadata`` set each key on the cached snapshot while it validated them,
and ``items.replace`` assigned the items to it before saving. A typo after a
valid key, or a write the server rejected, left the change in the cache, and
the next write on the record sent it. A successful metadata write also left the
listing summary in place, so ``label`` reported the old value.
"""

from __future__ import annotations

import asyncio
import json
from typing import Any

import httpx2
import pytest

import sasvi
from sasvi.auth import StaticTokenProvider
from sasvi.errors import DocumentOperationError

_LIST = {
    "id": 7,
    "name": "colors",
    "label": "Old",
    "description": "d",
    "archived": False,
    "maxCodeLength": 10,
    "alphabeticalSort": False,
    "items": [{"id": 1, "code": "R", "label": "Red", "archived": False, "displayIndex": 0}],
}


class _Tenant:
    def __init__(self) -> None:
        self.state = dict(_LIST)
        self.puts: list[dict[str, Any]] = []
        self.reject_next_put = False

    def __call__(self, request: httpx2.Request) -> httpx2.Response:
        if request.method == "GET" and request.url.path.endswith("/referenceLists"):
            summary = {key: self.state[key] for key in ("id", "name", "label", "archived")}
            return httpx2.Response(200, json={"items": [summary], "count": 1, "start": 0})
        if request.method == "GET":
            return httpx2.Response(200, json=self.state, headers={"ETag": '"v1"'})
        if request.method == "PUT":
            body = json.loads(request.content)
            self.puts.append(body)
            if self.reject_next_put:
                self.reject_next_put = False
                return httpx2.Response(400, json={"message": "label rejected"})
            self.state = body
            return httpx2.Response(200, json=body, headers={"ETag": '"v2"'})
        return httpx2.Response(404)


def _client(tenant: _Tenant) -> sasvi.SVIClient:
    transport = httpx2.MockTransport(tenant)
    return sasvi.SVIClient(
        config=sasvi.SVIConfig(
            base_url="https://viya.example.test",
            max_retries=0,
            sync_httpx_args={"transport": transport},
            async_httpx_args={"transport": transport},
        ),
        auth=StaticTokenProvider("t"),
    )


def test_a_metadata_write_is_visible_on_a_listed_record() -> None:
    tenant = _Tenant()
    with _client(tenant) as client:
        from sasvi._generated.datahub.models.reference_list_summary import (
            ReferenceListSummary,
        )
        from sasvi.reference_lists.service import ReferenceListRecord

        # Records from a summary listing carry only the summary, as list() builds them.
        summary = {key: _LIST[key] for key in ("id", "name", "label", "archived")}
        record = ReferenceListRecord(
            datahub_api=client.api.datahub,
            name="colors",
            summary=ReferenceListSummary.from_dict(summary),
        )
        record.update_metadata(label="New")
        assert record.label == "New"
        assert record.to_dict().get("label") in {"New", None}


def test_a_rejected_key_changes_nothing_and_sends_nothing() -> None:
    tenant = _Tenant()
    with _client(tenant) as client:
        record = client.admin.reference_lists.get(name="colors")
        assert record is not None
        with pytest.raises(AttributeError):
            record.update_metadata(label="Typo", bogus=True)
        assert tenant.puts == []
        record.items.replace([{"code": "G", "label": "Green"}])
    assert tenant.puts[-1]["label"] == "Old"


def test_a_server_rejected_write_is_not_resent_by_the_next_write() -> None:
    tenant = _Tenant()
    tenant.reject_next_put = True
    with _client(tenant) as client:
        record = client.admin.reference_lists.get(name="colors")
        assert record is not None
        with pytest.raises(DocumentOperationError):
            record.update_metadata(label="BadByServer")
        record.items.replace([{"code": "G", "label": "Green"}])
    assert tenant.puts[-1]["label"] == "Old"


def test_async_paths_do_not_resend_a_rejected_write() -> None:
    tenant = _Tenant()
    tenant.reject_next_put = True

    async def run() -> None:
        async with _client(tenant) as client:
            record = await client.admin.reference_lists.get_async(name="colors")
            assert record is not None
            with pytest.raises(DocumentOperationError):
                await record.update_metadata_async(label="BadByServer")
            await record.items.replace_async([{"code": "G", "label": "Green"}])

    asyncio.run(run())
    assert tenant.puts[-1]["label"] == "Old"
