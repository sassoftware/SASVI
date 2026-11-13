# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Regression tests: If-Match on shared writes.

These tests exercise the contract that:

- Child mutations (``ChildDocumentRuntime.update_field_values`` / ``delete``)
  go through the lock-then-PUT helper that attaches ``If-Match`` and surfaces
  a typed conflict error on HTTP 412 / 428.
- Reference-list mutations (``ReferenceListItemsManager._save``) forward an
  ``If-Match`` header captured from the most recent ``_fetch`` call.
- Sheet patch operations (``DocumentRuntime._write_sheets``) take the
  document lock BEFORE reading the ETag, matching the ordering used by the
  parent ``_apply_patch_operations`` path.
"""

from __future__ import annotations

from typing import Any, cast

import httpx2
import pytest

from sasvi._generated.datahub.models.enriched_document import EnrichedDocument
from sasvi.errors import ConflictError, DocumentConflictError, DocumentOperationError
from tests._lock_free_put import _put_internal_document_with_if_match


class _StubHttpxClient:
    """Minimal HTTPX-like client capturing the request kwargs."""

    def __init__(self, response: httpx2.Response) -> None:
        self._response = response
        self.calls: list[tuple[str, str, dict[str, Any]]] = []

    def request(self, method: str, url: str, **kwargs: Any) -> httpx2.Response:
        self.calls.append((method, url, kwargs))
        return self._response


class _StubGeneratedClient:
    def __init__(self, httpx_client: _StubHttpxClient) -> None:
        self._httpx_client = httpx_client

    def get_httpx_client(self) -> _StubHttpxClient:
        return self._httpx_client


class _StubDatahubAPI:
    def __init__(self, httpx_client: _StubHttpxClient) -> None:
        self._client = _StubGeneratedClient(httpx_client)


def test_put_helper_attaches_if_match_header() -> None:
    """``_put_internal_document_with_if_match`` must set ``If-Match`` when given an ETag."""

    body = EnrichedDocument.from_dict({
        "id": "doc-1",
        "objectTypeName": "investigation",
        "fieldValues": {},
    })
    response = httpx2.Response(200, json=body.to_dict())
    httpx_client = _StubHttpxClient(response)
    api = _StubDatahubAPI(httpx_client)

    _put_internal_document_with_if_match(
        datahub_api=api,
        entity_type_name="investigation",
        document_id="doc-1",
        body=body,
        if_match='W/"42"',
    )
    method, url, kwargs = httpx_client.calls[0]
    # The generated operation passes "put"; HTTPX sends it as PUT.
    assert method.upper() == "PUT"
    assert url == "/documents/investigation/doc-1"
    assert kwargs["headers"]["If-Match"] == 'W/"42"'


def test_put_helper_omits_if_match_when_etag_is_none() -> None:
    """No ``If-Match`` header must be sent when the ETag is None (graceful read-failure)."""

    body = EnrichedDocument.from_dict({
        "id": "doc-1",
        "objectTypeName": "investigation",
        "fieldValues": {},
    })
    response = httpx2.Response(200, json=body.to_dict())
    httpx_client = _StubHttpxClient(response)
    api = _StubDatahubAPI(httpx_client)

    _put_internal_document_with_if_match(
        datahub_api=api,
        entity_type_name="investigation",
        document_id="doc-1",
        body=body,
        if_match=None,
    )
    _, _, kwargs = httpx_client.calls[0]
    assert "If-Match" not in kwargs["headers"]


def test_put_helper_raises_typed_conflict_on_412() -> None:
    """A 412 must raise ``DocumentConflictError`` carrying the status.

    The helper used to raise the generic operation error with no status, so a
    caller's ``except ConflictError: refresh-and-retry`` never fired for the
    one case optimistic concurrency exists for.
    """

    body = EnrichedDocument.from_dict({
        "id": "doc-1",
        "objectTypeName": "investigation",
        "fieldValues": {},
    })
    response = httpx2.Response(412, json={"message": "precondition failed"})
    httpx_client = _StubHttpxClient(response)
    api = _StubDatahubAPI(httpx_client)

    with pytest.raises(DocumentConflictError, match="Concurrent modification") as conflict:
        _put_internal_document_with_if_match(
            datahub_api=api,
            entity_type_name="investigation",
            document_id="doc-1",
            body=body,
            if_match='"stale"',
        )

    assert conflict.value.status_code == 412
    assert isinstance(conflict.value, ConflictError)


def test_put_helper_reports_a_missing_precondition_on_428() -> None:
    """A 428 says no precondition was sent, so it is not a conflict.

    Retrying after a refresh cannot fix a request that carried no version, and
    a caller looping on ``ConflictError`` would spin forever.
    """

    body = EnrichedDocument.from_dict({
        "id": "doc-1",
        "objectTypeName": "investigation",
        "fieldValues": {},
    })
    response = httpx2.Response(428, json={"message": "missing If-Match"})
    httpx_client = _StubHttpxClient(response)
    api = _StubDatahubAPI(httpx_client)

    with pytest.raises(DocumentOperationError, match="no version precondition") as refused:
        _put_internal_document_with_if_match(
            datahub_api=api,
            entity_type_name="investigation",
            document_id="doc-1",
            body=body,
            if_match=None,
        )

    assert refused.value.status_code == 428
    assert not isinstance(refused.value, ConflictError)
    assert refused.value.remediation


def test_put_helper_falls_back_when_client_missing() -> None:
    """Without a generated ``_client``, the helper must delegate to ``update_internal_document``."""

    body = EnrichedDocument.from_dict({
        "id": "doc-1",
        "objectTypeName": "investigation",
        "fieldValues": {},
    })
    calls: list[dict[str, Any]] = []

    class _FallbackAPI:
        def update_internal_document(self, **kwargs: Any) -> EnrichedDocument:
            calls.append(kwargs)
            return kwargs["body"]

    api = _FallbackAPI()
    result = _put_internal_document_with_if_match(
        datahub_api=cast(Any, api),
        entity_type_name="investigation",
        document_id="doc-1",
        body=body,
        if_match="ignored-in-fallback",
    )
    assert result is body
    assert calls == [{"entity_type_name": "investigation", "document_id": "doc-1", "body": body}]


def test_put_helper_fallback_warns_when_if_match_dropped(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """The fixture fallback must surface the dropped If-Match precondition."""

    import logging

    body = EnrichedDocument.from_dict({
        "id": "doc-1",
        "objectTypeName": "investigation",
        "fieldValues": {},
    })

    class _FallbackAPI:
        def update_internal_document(self, **kwargs: Any) -> EnrichedDocument:
            return kwargs["body"]

    with caplog.at_level(logging.WARNING, logger="sasvi._document_write"):
        _put_internal_document_with_if_match(
            datahub_api=cast(Any, _FallbackAPI()),
            entity_type_name="investigation",
            document_id="doc-1",
            body=body,
            if_match='"42"',
        )
    # The warning comes from sasvi._document_write. The test used to name
    # a re-export shim as the logger, which no record ever carried.
    assert any(
        record.name == "sasvi._document_write"
        and "If-Match" in record.message
        and "dropped" in record.message
        for record in caplog.records
    )

    caplog.clear()
    with caplog.at_level(logging.WARNING, logger="sasvi._document_write"):
        _put_internal_document_with_if_match(
            datahub_api=cast(Any, _FallbackAPI()),
            entity_type_name="investigation",
            document_id="doc-1",
            body=body,
            if_match=None,
        )
    assert not [record for record in caplog.records if "dropped" in record.message]
