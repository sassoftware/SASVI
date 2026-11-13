# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""One locked-write primitive, tested once, for every document write.

Each case runs against the sync and the async twin. The order of operations,
the 412 and 428 typing, the unlock that must never replace the write's own
outcome, and the unlock that must finish when its caller is cancelled were
each wrong at one or more of the seven hand-written copies this replaces.
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Callable
from typing import Any

import httpx2
import pytest

from sasvi._document_write import (
    DeleteDocumentWrite,
    JsonPatchWrite,
    LockedWriteResult,
    PutDocumentWrite,
    RawJsonPatchWrite,
    WriteRequest,
    locked_write,
    locked_write_async,
)
from sasvi._generated.datahub.models.enriched_document import EnrichedDocument
from sasvi._generated.datahub.models.json_patch_replace_operation import JsonPatchReplaceOperation
from sasvi._generated.datahub.models.sas_error import SasError
from sasvi.errors import (
    ConflictError,
    DocumentConflictError,
    DocumentOperationError,
    MalformedResponseError,
    NetworkError,
    TransientError,
)

BASE = "https://viya.example.test/svi-datahub"
DOC = {"objectTypeName": "person", "id": "42", "fieldValues": {"title": "new", "version": 8}}
LOGGER = "sasvi._document_write"


class _Headers:
    def __init__(self, etag: str | None) -> None:
        self.headers = {} if etag is None else {"ETag": etag}
        self.status_code = 200
        self.content = b""


class _GeneratedClient:
    def __init__(self, handler: Callable[[httpx2.Request], httpx2.Response]) -> None:
        self._sync = httpx2.Client(transport=httpx2.MockTransport(handler), base_url=BASE)
        self._async = httpx2.AsyncClient(transport=httpx2.MockTransport(handler), base_url=BASE)

    def get_httpx_client(self) -> httpx2.Client:
        return self._sync

    def get_async_httpx_client(self) -> httpx2.AsyncClient:
        return self._async


class FakeDatahub:
    """Records the order of calls; each behaviour is one constructor switch."""

    def __init__(
        self,
        *,
        etag: str | None = '"v7"',
        lock_result: Any = None,
        lock_raises: BaseException | None = None,
        unlock_result: Any = None,
        unlock_raises: BaseException | None = None,
        patch_results: list[Any] | None = None,
        handler: Callable[[httpx2.Request], httpx2.Response] | None = None,
        patch_hangs: bool = False,
        unlock_checkpoints: int = 0,
    ) -> None:
        self.log: list[Any] = []
        self._etag = etag
        self._lock_result = lock_result
        self._lock_raises = lock_raises
        self._unlock_result = unlock_result
        self._unlock_raises = unlock_raises
        self._patch_results = list(patch_results if patch_results is not None else [_document()])
        self._patch_hangs = patch_hangs
        self._unlock_checkpoints = unlock_checkpoints
        if handler is not None:

            def recording(request: httpx2.Request) -> httpx2.Response:
                self.log.append((request.method, request.headers.get("If-Match")))
                return handler(request)

            self._client = _GeneratedClient(recording)

    # --- lock -------------------------------------------------------------
    def create_document_lock(self, **_kw: Any) -> Any:
        self.log.append("LOCK")
        if self._lock_raises is not None:
            raise self._lock_raises
        return self._lock_result

    async def create_document_lock_async(self, **kw: Any) -> Any:
        return self.create_document_lock(**kw)

    def delete_document_lock(self, **_kw: Any) -> Any:
        self.log.append("UNLOCK")
        if self._unlock_raises is not None:
            raise self._unlock_raises
        return self._unlock_result

    async def delete_document_lock_async(self, **_kw: Any) -> Any:
        self.log.append("UNLOCK(start)")
        for _ in range(self._unlock_checkpoints):
            await asyncio.sleep(0)
        if self._unlock_raises is not None:
            raise self._unlock_raises
        self.log.append("UNLOCK")
        return self._unlock_result

    # --- reads and writes ---------------------------------------------------
    def headers_for_document_detailed(self, **_kw: Any) -> _Headers:
        self.log.append("HEAD")
        return _Headers(self._etag)

    async def headers_for_document_detailed_async(self, **kw: Any) -> _Headers:
        return self.headers_for_document_detailed(**kw)

    def patch_document(self, *, if_match: Any, **_kw: Any) -> Any:
        self.log.append(("PATCH", if_match if isinstance(if_match, str) else None))
        return self._patch_results.pop(0)

    async def patch_document_async(self, **kw: Any) -> Any:
        if self._patch_hangs:
            self.log.append("PATCH(start)")
            await asyncio.Event().wait()
        return self.patch_document(**kw)

    def update_internal_document(self, **_kw: Any) -> Any:
        self.log.append("PUT(generated)")
        return _document()

    async def update_internal_document_async(self, **kw: Any) -> Any:
        return self.update_internal_document(**kw)

    def delete_internal_document(self, **_kw: Any) -> Any:
        self.log.append("DELETE")
        return None

    async def delete_internal_document_async(self, **kw: Any) -> Any:
        return self.delete_internal_document(**kw)


def _document() -> EnrichedDocument:
    return EnrichedDocument.from_dict(DOC)


def _patch() -> JsonPatchWrite:
    return JsonPatchWrite([
        JsonPatchReplaceOperation(op="replace", path="/fieldValues/title", value="new")
    ])


def _run(
    kind: str,
    api: FakeDatahub,
    *,
    build: Callable[[Any, str | None], WriteRequest] | None = None,
    state: Any = "STATE",
    **options: Any,
) -> LockedWriteResult[Any]:
    """Drive either twin with the same arguments."""
    chosen = build or (lambda _state, _if_match: _patch())
    common = dict(
        document_type="person", document_id="42", operation="Field update", build=chosen, **options
    )

    def read() -> Any:
        api.log.append("READ")
        return state

    if kind == "sync":
        return locked_write(api, read=read, **common)

    async def read_async() -> Any:
        return read()

    return asyncio.run(locked_write_async(api, read=read_async, **common))


KINDS = pytest.mark.parametrize("kind", ["sync", "async"])


def _steps(api: FakeDatahub) -> list[Any]:
    return [step for step in api.log if step != "UNLOCK(start)"]


@KINDS
def test_the_state_is_read_under_the_lock_after_the_etag(kind: str) -> None:
    api = FakeDatahub()
    seen: list[Any] = []

    def build(state: Any, if_match: str | None) -> WriteRequest:
        seen.append((state, if_match))
        return _patch()

    result = _run(kind, api, build=build)

    assert _steps(api) == ["LOCK", "HEAD", "READ", ("PATCH", '"v7"'), "UNLOCK"]
    assert seen == [("STATE", '"v7"')]
    assert result.state == "STATE"
    assert (result.if_match, result.precondition_source) == ('"v7"', "etag")
    assert result.document is not None


@KINDS
def test_a_tenant_without_etags_falls_back_to_the_version_read_under_the_lock(kind: str) -> None:
    api = FakeDatahub(etag=None)

    result = _run(kind, api, state={"version": 7}, version_of=lambda state: state["version"])

    assert ("PATCH", "7") in api.log
    assert result.precondition_source == "version"


@KINDS
def test_a_write_with_no_precondition_at_all_says_so(
    kind: str, caplog: pytest.LogCaptureFixture
) -> None:
    api = FakeDatahub(etag=None)

    with caplog.at_level(logging.WARNING, logger=LOGGER):
        result = _run(kind, api)

    assert result.precondition_source == "none"
    assert "no ETag or version precondition" in caplog.text
    assert "person/42" in caplog.text


@KINDS
def test_a_delete_skips_the_etag_read(kind: str) -> None:
    api = FakeDatahub()

    result = _run(kind, api, build=lambda _s, _m: DeleteDocumentWrite(), precondition=False)

    assert _steps(api) == ["LOCK", "READ", "DELETE", "UNLOCK"]
    assert result.document is None


@KINDS
def test_a_conflict_reaches_the_caller_as_a_conflict(kind: str) -> None:
    api = FakeDatahub(patch_results=[SasError(http_status_code=412, message="stale")])

    with pytest.raises(DocumentConflictError) as caught:
        _run(kind, api)

    assert caught.value.status_code == 412
    assert _steps(api)[-1] == "UNLOCK"


@KINDS
def test_the_no_precondition_retry_stays_inside_one_lock_window(
    kind: str, caplog: pytest.LogCaptureFixture
) -> None:
    """The retry used to take a second lock, with a body read before the first."""
    api = FakeDatahub(patch_results=[SasError(http_status_code=412, message="stale"), _document()])

    with caplog.at_level(logging.WARNING, logger=LOGGER):
        result = _run(kind, api, allow_missing_if_match=True)

    assert _steps(api) == ["LOCK", "HEAD", "READ", ("PATCH", '"v7"'), ("PATCH", None), "UNLOCK"]
    assert "last-writer-wins" in caplog.text
    assert result.document is not None


@KINDS
def test_the_retry_is_off_unless_asked_for(kind: str) -> None:
    api = FakeDatahub(patch_results=[SasError(http_status_code=412, message="stale"), _document()])

    with pytest.raises(ConflictError):
        _run(kind, api)

    assert api.log.count(("PATCH", '"v7"')) == 1
    assert ("PATCH", None) not in api.log


# --- the unlock never replaces the write's own outcome ----------------------


@KINDS
def test_a_failed_unlock_after_a_committed_write_still_returns_the_result(
    kind: str, caplog: pytest.LogCaptureFixture
) -> None:
    api = FakeDatahub(unlock_raises=NetworkError("connection reset", outcome_unknown=True))

    with caplog.at_level(logging.WARNING, logger=LOGGER):
        result = _run(kind, api)

    assert result.document is not None
    assert "Failed to release the document lock on person/42" in caplog.text
    assert "Field update succeeded" in caplog.text
    assert "release_lock()" in caplog.text


@KINDS
def test_a_failed_unlock_does_not_hide_a_conflict(kind: str) -> None:
    """A blip on the unlock used to turn a 412 into a TransientError."""
    api = FakeDatahub(
        patch_results=[SasError(http_status_code=412, message="stale")],
        unlock_raises=NetworkError("connection reset", outcome_unknown=True),
    )

    with pytest.raises(ConflictError) as caught:
        _run(kind, api)

    assert not isinstance(caught.value, TransientError)


@KINDS
def test_an_unlock_the_service_refused_is_logged(
    kind: str, caplog: pytest.LogCaptureFixture
) -> None:
    """A refusal comes back as an error model, not an exception. It was dropped."""
    api = FakeDatahub(unlock_result=SasError(http_status_code=403, message="not the lock owner"))

    with caplog.at_level(logging.WARNING, logger=LOGGER):
        _run(kind, api)

    assert "not the lock owner" in caplog.text


@KINDS
def test_a_refused_lock_is_not_released(kind: str) -> None:
    """Someone else may own it."""
    api = FakeDatahub(lock_result=SasError(http_status_code=409, message="locked by another user"))

    with pytest.raises(DocumentOperationError):
        _run(kind, api)

    assert api.log == ["LOCK"]


@KINDS
def test_a_lock_request_that_may_have_landed_is_released(kind: str) -> None:
    api = FakeDatahub(lock_raises=NetworkError("read timeout", outcome_unknown=True))

    with pytest.raises(NetworkError):
        _run(kind, api)

    assert _steps(api) == ["LOCK", "UNLOCK"]


@KINDS
def test_a_lock_request_that_never_left_is_not_released(kind: str) -> None:
    api = FakeDatahub(lock_raises=NetworkError("connect refused", outcome_unknown=False))

    with pytest.raises(NetworkError):
        _run(kind, api)

    assert api.log == ["LOCK"]


# --- raw writes --------------------------------------------------------------


def _raw(sheets: list[dict[str, Any]]) -> RawJsonPatchWrite:
    return RawJsonPatchWrite([{"op": "add", "path": "/sheets", "value": sheets}])


@KINDS
def test_a_raw_patch_carries_the_precondition_and_parses_the_document(kind: str) -> None:
    api = FakeDatahub(handler=lambda _request: httpx2.Response(200, json=DOC))

    result = _run(kind, api, build=lambda _s, _m: _raw([{"id": 1}]))

    assert _steps(api) == ["LOCK", "HEAD", "READ", ("PATCH", '"v7"'), "UNLOCK"]
    assert result.document is not None
    assert result.document.id == "42"


@KINDS
def test_a_raw_put_carries_the_precondition(kind: str) -> None:
    api = FakeDatahub(handler=lambda _request: httpx2.Response(200, json=DOC))

    _run(kind, api, build=lambda _s, _m: PutDocumentWrite(_document()))

    assert ("PUT", '"v7"') in api.log


@KINDS
@pytest.mark.parametrize(
    ("status", "error", "is_conflict"),
    [(412, DocumentConflictError, True), (428, DocumentOperationError, False)],
)
def test_raw_writes_type_412_and_428_the_same_way(
    kind: str, status: int, error: type[Exception], is_conflict: bool
) -> None:
    api = FakeDatahub(handler=lambda _request: httpx2.Response(status, json={"message": "no"}))

    with pytest.raises(error) as caught:
        _run(kind, api, build=lambda _s, _m: PutDocumentWrite(_document()))

    assert caught.value.status_code == status  # type: ignore[attr-defined]
    assert isinstance(caught.value, ConflictError) is is_conflict
    assert _steps(api)[-1] == "UNLOCK"


@KINDS
def test_a_raw_retry_without_the_precondition_shares_the_lock_window(kind: str) -> None:
    answers = [httpx2.Response(412, json={"message": "stale"}), httpx2.Response(200, json=DOC)]
    api = FakeDatahub(etag=None, handler=lambda _request: answers.pop(0))

    _run(
        kind,
        api,
        state={"version": 7},
        version_of=lambda state: state["version"],
        build=lambda _s, _m: _raw([{"id": 1}]),
        allow_missing_if_match=True,
    )

    assert _steps(api) == ["LOCK", "HEAD", "READ", ("PATCH", "7"), ("PATCH", None), "UNLOCK"]


@KINDS
def test_an_unreadable_success_body_is_not_reported_as_a_failed_write(kind: str) -> None:
    api = FakeDatahub(handler=lambda _request: httpx2.Response(200, content=b"<html>ok</html>"))

    with pytest.raises(MalformedResponseError):
        _run(kind, api, build=lambda _s, _m: _raw([{"id": 1}]))


@KINDS
def test_a_fake_without_an_http_client_still_works(
    kind: str, caplog: pytest.LogCaptureFixture
) -> None:
    api = FakeDatahub()

    _run(kind, api, build=lambda _s, _m: _raw([{"id": 1}]))
    with caplog.at_level(logging.WARNING, logger=LOGGER):
        _run(kind, api, build=lambda _s, _m: PutDocumentWrite(_document()))

    assert ("PATCH", '"v7"') in api.log
    assert "PUT(generated)" in api.log
    assert "If-Match '\"v7\"' dropped" in caplog.text


# --- cancellation -------------------------------------------------------------


async def _cancelled_write(
    api: FakeDatahub, cancel: Callable[[asyncio.Task[Any]], Any]
) -> list[Any]:
    async def read() -> str:
        return "STATE"

    task = asyncio.ensure_future(
        locked_write_async(
            api,
            document_type="person",
            document_id="42",
            operation="Field update",
            read=read,
            build=lambda _state, _if_match: _patch(),
        )
    )
    while "PATCH(start)" not in api.log:
        await asyncio.sleep(0)
    await cancel(task)
    with pytest.raises(asyncio.CancelledError):
        await task
    # The caller is gone. The unlock belongs to the loop now; let it finish.
    for _ in range(20):
        await asyncio.sleep(0)
    return api.log


async def _cancel_once(task: asyncio.Task[Any]) -> None:
    task.cancel()


async def _cancel_twice(task: asyncio.Task[Any]) -> None:
    task.cancel()
    await asyncio.sleep(0)
    task.cancel()


async def _cancel_every_tick(task: asyncio.Task[Any]) -> None:
    """What a level-triggered cancel scope (anyio, so FastMCP) does to a task."""

    async def keep_cancelling() -> None:
        while not task.done():
            task.cancel()
            await asyncio.sleep(0)

    asyncio.ensure_future(keep_cancelling())


@pytest.mark.parametrize(
    "cancel", [_cancel_once, _cancel_twice, _cancel_every_tick], ids=lambda fn: fn.__name__
)
def test_the_lock_is_released_however_the_caller_is_cancelled(
    cancel: Callable[[asyncio.Task[Any]], Any],
) -> None:
    api = FakeDatahub(patch_hangs=True, unlock_checkpoints=3)

    log = asyncio.run(_cancelled_write(api, cancel))

    assert log[:3] == ["LOCK", "HEAD", "PATCH(start)"]
    assert log[-1] == "UNLOCK", log


def test_cancellation_while_taking_the_lock_still_releases_it() -> None:
    class SlowLock(FakeDatahub):
        async def create_document_lock_async(self, **_kw: Any) -> Any:
            self.log.append("LOCK(start)")
            await asyncio.Event().wait()

    async def scenario() -> list[Any]:
        api = SlowLock()

        async def read() -> str:
            return "STATE"

        task = asyncio.ensure_future(
            locked_write_async(
                api,
                document_type="person",
                document_id="42",
                operation="Field update",
                read=read,
                build=lambda _state, _if_match: _patch(),
            )
        )
        while "LOCK(start)" not in api.log:
            await asyncio.sleep(0)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        for _ in range(5):
            await asyncio.sleep(0)
        return api.log

    assert asyncio.run(scenario())[-1] == "UNLOCK"


# The precondition HEAD's status was never read. A 404 or 400 fell
# through to the version fallback and the write went out anyway.


class _RejectingHeadDatahub(FakeDatahub):
    def __init__(self, status: int) -> None:
        super().__init__(patch_results=[_document()])
        self._head_status = status

    def headers_for_document_detailed(self, **_kw: Any) -> _Headers:
        self.log.append("HEAD")
        headers = _Headers(None)
        headers.status_code = self._head_status
        headers.content = b'{"message": "rejected"}'
        return headers


@KINDS
def test_a_404_precondition_read_stops_the_write(kind: str) -> None:
    from sasvi.errors import DocumentNotFoundError

    api = _RejectingHeadDatahub(404)
    with pytest.raises(DocumentNotFoundError):
        _run(kind, api)
    assert not any(isinstance(step, tuple) and step[0] == "PATCH" for step in api.log)
    assert "UNLOCK" in api.log


@KINDS
def test_a_rejected_precondition_read_stops_the_write(kind: str) -> None:
    api = _RejectingHeadDatahub(400)
    with pytest.raises(DocumentOperationError):
        _run(kind, api)
    assert not any(isinstance(step, tuple) and step[0] == "PATCH" for step in api.log)


@KINDS
def test_a_service_without_head_falls_back_to_the_version_with_a_warning(
    kind: str, caplog: pytest.LogCaptureFixture
) -> None:
    api = _RejectingHeadDatahub(405)
    with caplog.at_level(logging.WARNING):
        result = _run(kind, api, version_of=lambda _state: 3)
    assert result.if_match == "3"
    assert "using the document version instead" in caplog.text


# A 2xx body that decodes but is not a document is the same "the write
# landed, the SDK cannot read it" case as a non-JSON body. It raised a bare
# TypeError or ValueError with no status, and an empty object or list was
# reported as a committed document whose id was UNSET.
@KINDS
@pytest.mark.parametrize("write", ["patch", "put"])
@pytest.mark.parametrize(
    "body",
    [
        b"null",
        b"[]",
        b"[1]",
        b'"str"',
        b"123",
        b'{"fieldValues": [1]}',
        b'{"validFrom": "bad"}',
        b"{}",
    ],
)
def test_a_success_body_that_is_not_a_document_is_a_malformed_response(
    kind: str, write: str, body: bytes
) -> None:
    api = FakeDatahub(
        handler=lambda _request: httpx2.Response(
            200, content=body, headers={"Content-Type": "application/json"}
        )
    )
    build = (
        (lambda _s, _m: _raw([{"id": 1}]))
        if write == "patch"
        else (lambda _s, _m: PutDocumentWrite(_document()))
    )

    with pytest.raises(MalformedResponseError, match="may have been applied") as raised:
        _run(kind, api, build=build)

    assert raised.value.status_code == 200
    assert "UNLOCK" in api.log
