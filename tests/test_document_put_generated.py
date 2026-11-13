# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""The locked document PUT goes through the generated operation.

The generated ``update_internal_document`` declared no ``If-Match``, so every
locked whole-document PUT was sent by hand through the hardened client. The
generator now declares the header and the PUT goes through the operation. These
tests pin that the wire request and every failure read exactly as the hand-sent
PUT did.
"""

from __future__ import annotations

import asyncio
import inspect
import json
from typing import Any

import httpx2
import pytest

import sasvi._document_write as document_write
from sasvi import SVIClient, SVIConfig
from sasvi._document_write import (
    PutDocumentWrite,
    _document_from_response,
    _put_body,
    _send_once,
    _send_once_async,
)
from sasvi._generated.datahub.models.enriched_document import EnrichedDocument
from sasvi.api import DatahubAPI
from sasvi.auth import StaticTokenProvider
from sasvi.errors import SVIError

BASE = "https://viya.example.test"
PATH = "/svi-datahub/documents/parent/p1"

_DOCUMENT: dict[str, Any] = {
    "id": "p1",
    "objectTypeName": "parent",
    "fieldValues": {"version": 3, "name": "Ünïcode"},
    "sheets": [
        {
            "id": 1,
            "type": "NOTESHEET",
            "name": "page",
            "cells": [{"id": 1, "type": "Live", "row": 0, "position": 0}],
        }
    ],
}


def _client(handler: Any, *, raise_on_unexpected_status: bool = True) -> SVIClient:
    transport = httpx2.MockTransport(handler)
    return SVIClient(
        config=SVIConfig(
            base_url=BASE,
            sync_httpx_args={"transport": transport},
            async_httpx_args={"transport": transport},
            max_retries=0,
            raise_on_unexpected_status=raise_on_unexpected_status,
        ),
        auth=StaticTokenProvider("fictional-token"),
        echo_connection=False,
    )


def _put(client: SVIClient, mode: str, if_match: str | None) -> EnrichedDocument | None:
    args = (client.api.datahub, PutDocumentWrite(EnrichedDocument.from_dict(_DOCUMENT)), if_match)
    kwargs = {"operation": "update", "document_type": "parent", "document_id": "p1"}
    if mode == "sync":
        return _send_once(*args, **kwargs)
    return asyncio.run(_send_once_async(*args, **kwargs))


def test_the_generated_put_takes_if_match() -> None:
    for name in (
        "update_internal_document",
        "update_internal_document_async",
        "update_internal_document_detailed",
        "update_internal_document_detailed_async",
    ):
        assert "if_match" in inspect.signature(getattr(DatahubAPI, name)).parameters, name


@pytest.mark.parametrize("mode", ["sync", "async"])
@pytest.mark.parametrize("if_match", ['"etag-7"', None])
def test_the_put_is_byte_for_byte_the_hand_sent_one(mode: str, if_match: str | None) -> None:
    seen: list[httpx2.Request] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        seen.append(request)
        return httpx2.Response(200, json=_DOCUMENT)

    client = _client(handler)
    document = _put(client, mode, if_match)

    assert isinstance(document, EnrichedDocument)
    (request,) = seen
    # What the hand-sent PUT put on the wire, built the way it built it.
    expected = httpx2.Request(
        "PUT",
        f"{BASE}{PATH}",
        json=_put_body(EnrichedDocument.from_dict(_DOCUMENT)),
        headers={"Content-Type": "application/json"},
    )
    assert request.method == "PUT"
    assert request.url == expected.url
    assert request.content == expected.content
    # The stored casing, not the model's upper-cased "LIVE".
    assert json.loads(request.content)["sheets"][0]["cells"][0]["type"] == "Live"
    assert request.headers["Content-Type"] == "application/json"
    assert request.headers.get("If-Match") == if_match
    # Neither path names an Accept of its own; HTTPX's default applies to both.
    assert request.headers["Accept"] == expected.headers.get("Accept", "*/*")


@pytest.mark.parametrize("mode", ["sync", "async"])
def test_the_put_runs_through_the_generated_operation(
    mode: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls: list[str] = []
    op = document_write._put_document_op
    for name in ("sync_detailed", "asyncio_detailed"):
        original = getattr(op, name)

        def spy(*args: Any, _original: Any = original, _name: str = name, **kw: Any) -> Any:
            calls.append(_name)
            return _original(*args, **kw)

        monkeypatch.setattr(op, name, spy)

    client = _client(lambda request: httpx2.Response(200, json=_DOCUMENT))
    _put(client, mode, "1")
    assert calls == ["sync_detailed" if mode == "sync" else "asyncio_detailed"]


_REPLIES = [
    pytest.param(412, b'{"message": "stale"}', id="412-modelled"),
    pytest.param(428, b'{"message": "no precondition"}', id="428-modelled"),
    pytest.param(400, b'{"message": "bad", "errorCode": 9032}', id="400-modelled"),
    pytest.param(404, b'{"message": "gone"}', id="404-modelled"),
    pytest.param(409, b'{"message": "conflict"}', id="409-unmodelled"),
    pytest.param(500, b"<html>boom</html>", id="500-unmodelled"),
    pytest.param(403, b"", id="403-unmodelled"),
    pytest.param(200, b"not json", id="200-not-json"),
    pytest.param(200, b"[]", id="200-list"),
    pytest.param(200, b"{}", id="200-no-id"),
    pytest.param(201, b'{"id": "p1"}', id="201-unmodelled"),
]


def _failure(call: Any) -> SVIError | EnrichedDocument:
    try:
        return call()
    except SVIError as exc:
        return exc


@pytest.mark.parametrize("raise_on_unexpected_status", [True, False])
@pytest.mark.parametrize("mode", ["sync", "async"])
@pytest.mark.parametrize(("status", "content"), _REPLIES)
def test_every_reply_reads_as_it_did_when_sent_by_hand(
    mode: str, status: int, content: bytes, raise_on_unexpected_status: bool
) -> None:
    client = _client(
        lambda request: httpx2.Response(status, content=content),
        raise_on_unexpected_status=raise_on_unexpected_status,
    )
    got = _failure(lambda: _put(client, mode, '"etag"'))
    want = _failure(
        lambda: _document_from_response(
            httpx2.Response(status, content=content),
            operation="update",
            document_type="parent",
            document_id="p1",
        )
    )
    assert type(got) is type(want)
    if isinstance(want, SVIError):
        assert str(got) == str(want)
        assert getattr(got, "status_code", None) == getattr(want, "status_code", None)
    else:
        assert isinstance(got, EnrichedDocument)
        assert got.to_dict() == want.to_dict()
