# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""A stuck document lock can be released.

A killed process, a second Ctrl-C, or an event loop torn down straight after a
cancellation can leave a document locked. The write path's WARNING already
pointed to ``Document.release_lock()``, which did not exist. These tests pin
what it sends: a lock check first, a DELETE only when there is something to
release (or ``force=True``), and a raised error when the service refuses.
"""

from __future__ import annotations

import asyncio

import httpx2
import pytest

from sasvi import SVIClient, SVIConfig
from sasvi.alerts import Alert
from sasvi.auth import StaticTokenProvider
from sasvi.documents import Document
from sasvi.errors import SVIError

BASE_URL = "https://viya.example.test"
LOCK_PATH = "/svi-datahub/locks/documents"


class LockServer:
    """One document and its lock."""

    def __init__(self, *, locked: bool, unlock_status: int = 204) -> None:
        self.locked = locked
        self.unlock_status = unlock_status
        self.wire: list[str] = []

    def handler(self, request: httpx2.Request) -> httpx2.Response:
        path, method = request.url.path, request.method
        if method == "GET" and path == "/svi-datahub/documents/case/d1":
            return httpx2.Response(
                200,
                json={"id": "d1", "objectTypeName": "case", "fieldValues": {"title": "t"}},
            )
        if path == LOCK_PATH:
            assert dict(request.url.params) == {"type": "case", "id": "d1"}
            self.wire.append(method)
            if method == "GET":
                return httpx2.Response(200, json=self.locked)
            if method == "DELETE":
                if self.unlock_status != 204:
                    return httpx2.Response(
                        self.unlock_status,
                        json={"httpStatusCode": self.unlock_status, "message": "refused"},
                    )
                self.locked = False
                return httpx2.Response(204)
        return httpx2.Response(404, json={"message": f"unrouted {method} {path}"})


def _client(server: LockServer) -> SVIClient:
    transport = {"transport": httpx2.MockTransport(server.handler)}
    config = SVIConfig(
        base_url=BASE_URL,
        max_retries=0,
        retry_backoff_seconds=0.0,
        sync_httpx_args=transport,
        async_httpx_args=transport,
    )
    return SVIClient(config=config, auth=StaticTokenProvider("fictional-token"))


def _release(document: Document, kind: str, *, force: bool = False) -> bool:
    if kind == "sync":
        return document.release_lock(force=force)
    return asyncio.run(document.release_lock_async(force=force))


def _document(client: SVIClient) -> Document:
    document = client.documents.get(entity_type_name="case", document_id="d1")
    assert document is not None
    return document


@pytest.mark.parametrize("kind", ["sync", "async"])
def test_a_held_lock_is_released(kind: str) -> None:
    server = LockServer(locked=True)
    with _client(server) as client:
        document = _document(client)
        assert _release(document, kind) is True
        assert server.wire == ["GET", "DELETE"]
        assert document.checkout_state()["is_checked_out_by_me"] is False


@pytest.mark.parametrize("kind", ["sync", "async"])
def test_no_delete_is_sent_when_the_caller_holds_no_lock(kind: str) -> None:
    server = LockServer(locked=False)
    with _client(server) as client:
        assert _release(_document(client), kind) is False
    assert server.wire == ["GET"]


@pytest.mark.parametrize("kind", ["sync", "async"])
def test_force_skips_the_check_and_sends_the_delete(kind: str) -> None:
    server = LockServer(locked=False)
    with _client(server) as client:
        assert _release(_document(client), kind, force=True) is True
    assert server.wire == ["DELETE"]


@pytest.mark.parametrize("kind", ["sync", "async"])
@pytest.mark.parametrize("status", [403, 500])
def test_a_refused_release_raises(kind: str, status: int) -> None:
    """The internal release logs and carries on. This one is the recovery path."""
    server = LockServer(locked=True, unlock_status=status)
    with _client(server) as client:
        document = _document(client)
        with pytest.raises(SVIError) as caught:
            _release(document, kind)
    assert getattr(caught.value, "status_code", None) == status
    assert server.locked is True


@pytest.mark.parametrize("kind", ["sync", "async"])
@pytest.mark.parametrize("force", [True, False])
def test_a_release_that_answers_404_reports_no_lock(kind: str, force: bool) -> None:
    """A 404 on the unlock means no lock was held; it is not an error."""
    server = LockServer(locked=True, unlock_status=404)
    with _client(server) as client:
        assert _release(_document(client), kind, force=force) is False
    assert server.wire == (["DELETE"] if force else ["GET", "DELETE"])


def test_an_alert_inherits_release_lock() -> None:
    assert Alert.release_lock is Document.release_lock
    assert Alert.release_lock_async is Document.release_lock_async
