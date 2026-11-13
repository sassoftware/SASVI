# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""The one place a locked document write is spelled out.

:func:`locked_write` and :func:`locked_write_async` own the sequence. A caller
supplies what differs: how to read the state, and how to turn that state into a
request. Both run under the lock, in that order, so a body is never older than
its precondition.
"""
# A document write is lock, read the ETag, read the state to change, send the write with
# ``If-Match``, release the lock. That sequence was written out by hand at seven sites, and the
# copies had drifted into three safety levels. One read the state under the lock; the
# sheet writes still read it before, so a colleague's sheet saved in between was deleted by a
# write whose precondition could not fail. Two guarded the unlock; the others let an unlock
# failure replace the real outcome. None survived cancellation. Each fix landed on one copy.

from __future__ import annotations

import asyncio
import json
import logging
from collections.abc import Awaitable, Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Generic, Literal, TypeVar, cast

import httpx2

from ._document_runtime_sheets import _sheet_cell_api_type_value
from ._errors_build import http_status_error as _http_status_error
from ._errors_build import malformed_success_error as _malformed_success_error
from ._generated.datahub import errors as _datahub_errors
from ._generated.datahub.api.documents import update_internal_document as _put_document_op
from ._generated.datahub.models.enriched_document import EnrichedDocument
from ._generated.datahub.models.json_patch_add_operation import JsonPatchAddOperation
from ._generated.datahub.models.json_patch_remove_operation import JsonPatchRemoveOperation
from ._generated.datahub.models.json_patch_replace_operation import JsonPatchReplaceOperation
from ._generated.datahub.types import UNSET, Response
from ._generated_reply import generated_reply, generated_reply_async
from .api._namespace import _LazyOp
from .errors import (
    ConflictError,
    DeadlineExceededError,
    DocumentConflictError,
    DocumentOperationError,
    NetworkError,
    SVIError,
    ensure_datahub_success,
)

if TYPE_CHECKING:
    from ._generated.datahub.api.documents import patch_document as _patch_document_op
else:
    # Imported on first use, so building a client does not load it.
    _patch_document_op = _LazyOp("sasvi._generated.datahub.api.documents.patch_document")

logger = logging.getLogger(__name__)

StateT = TypeVar("StateT")

JsonPatchOperation = JsonPatchAddOperation | JsonPatchReplaceOperation | JsonPatchRemoveOperation
PreconditionSource = Literal["etag", "version", "none"]


@dataclass(frozen=True)
class JsonPatchWrite:
    """A JSON Patch sent through the generated ``patch_document`` operation."""

    operations: Sequence[JsonPatchOperation]


@dataclass(frozen=True)
class RawJsonPatchWrite:
    """A JSON Patch whose operations are sent exactly as given.

    Sheet payloads carry notesheet and worksheet shapes the generated patch
    models do not describe, so the operations bypass them. Against an API object
    with no generated client (a test fake), the write goes through the facade's
    ``patch_document`` instead.
    """

    operations: Sequence[Mapping[str, Any]]


@dataclass(frozen=True)
class PutDocumentWrite:
    """A whole-document PUT, used where children travel inside the parent."""

    body: EnrichedDocument


@dataclass(frozen=True)
class DeleteDocumentWrite:
    """A document delete. The service takes no precondition for it."""


WriteRequest = JsonPatchWrite | RawJsonPatchWrite | PutDocumentWrite | DeleteDocumentWrite


@dataclass(frozen=True)
class LockedWriteResult(Generic[StateT]):
    """What a locked write produced.

    Attributes:
        document: The document the service returned, or ``None`` when it
            returned no body (a delete, or a patch answered without one).
        state: What ``read`` returned under the lock.
        if_match: The precondition value the write carried, if any.
        precondition_source: Where that value came from.
    """

    document: EnrichedDocument | None
    state: StateT
    if_match: str | None
    precondition_source: PreconditionSource


def _no_version(_state: object) -> int | None:
    return None


def _has_http_client(datahub_api: Any) -> bool:
    client = getattr(datahub_api, "_client", None)
    return client is not None and hasattr(client, "get_httpx_client")


def _as_generated_operations(
    operations: Sequence[Mapping[str, Any]],
) -> list[JsonPatchOperation]:
    converted: list[JsonPatchOperation] = []
    for operation in operations:
        name = cast(str, operation["op"])
        path = cast(str, operation["path"])
        if name == "add":
            converted.append(
                JsonPatchAddOperation(op="add", path=path, value=operation.get("value"))
            )
        elif name == "replace":
            converted.append(
                JsonPatchReplaceOperation(op="replace", path=path, value=operation.get("value"))
            )
        elif name == "remove":
            converted.append(JsonPatchRemoveOperation(op="remove", path=path))
        else:
            raise DocumentOperationError(f"Unsupported JSON Patch operation {name!r}")
    return converted


def _resolve_precondition(
    etag: str | None,
    version: int | None,
    *,
    required: bool,
    operation: str,
    document_type: str,
    document_id: str,
) -> tuple[str | None, PreconditionSource]:
    if not required:
        return None, "none"
    if etag:
        return etag, "etag"
    if isinstance(version, int) and not isinstance(version, bool):
        return str(version), "version"
    # Rule 6: a write with nothing to check it against is last-writer-wins. Say so.
    logger.warning(
        "%s on %s/%s has no ETag or version precondition; the write may overwrite "
        "a concurrent edit.",
        operation,
        document_type,
        document_id,
    )
    return None, "none"


def _may_retry_without_precondition(exc: SVIError, *, allowed: bool, if_match: str | None) -> bool:
    return (
        allowed
        and if_match is not None
        and isinstance(exc, ConflictError)
        and exc.status_code == 412
    )


def _warn_retry_without_precondition(operation: str, document_type: str, document_id: str) -> None:
    # Some tenants send no ETag, the SDK falls back to ``version``, and
    # the service answers 412 because that is not the token it checks. Retrying
    # without a precondition is last-writer-wins, so it is never silent. The
    # retry runs inside the same lock window as the first attempt: it
    # used to take a second lock, with a body read before the first.
    logger.warning(
        "%s on %s/%s got 412 with If-Match; retrying without a precondition "
        "(last-writer-wins). A concurrent edit may be overwritten.",
        operation,
        document_type,
        document_id,
    )


def _document_from_response(
    response: httpx2.Response, *, operation: str, document_type: str, document_id: str
) -> EnrichedDocument:
    """Turn a raw write response into a document or the typed failure."""
    return _document_from_reply(
        response.status_code,
        response.content,
        operation=operation,
        document_type=document_type,
        document_id=document_id,
    )


def _document_from_reply(
    status_code: int,
    content: bytes,
    *,
    operation: str,
    document_type: str,
    document_id: str,
) -> EnrichedDocument:
    """Turn a write's status and body into a document or the typed failure.

    Args:
        status_code: HTTP status of the response to the PATCH or PUT.
        content: Its body.
        operation: What was attempted, for the error text.
        document_type: Entity type name.
        document_id: Document identifier.

    Returns:
        The document the service returned.

    Raises:
        DocumentConflictError: On 412, the document changed under the caller.
        DocumentOperationError: On 428 or any other refusal.
        MalformedResponseError: On a success status with an unreadable body.
    """
    target = f"{document_type}/{document_id}"
    if status_code == 412:
        # A stale precondition must reach ``except ConflictError``.
        raise DocumentConflictError(
            f"Concurrent modification detected on {target}: the document changed since it "
            "was read (HTTP 412). Refresh and retry the operation.",
            status_code=412,
            raw=content,
        )
    if status_code == 428:
        # No precondition was sent at all. A refresh and retry cannot fix that,
        # so this is deliberately not a ConflictError.
        raise DocumentOperationError(
            f"{operation} on {target} was refused because it carried no version "
            "precondition (HTTP 428).",
            status_code=428,
            remediation="Refresh the document so the write carries its version, then retry.",
            raw=content,
        )
    if status_code >= 400:
        raise _http_status_error(
            "document",
            f"{operation} on {target}",
            status_code=status_code,
            content=content,
        )
    # Only the JSON decode was guarded. A 2xx body that decoded but was
    # not a document (null, a list, a string, a member of the wrong shape)
    # raised a bare TypeError or ValueError with no status and no "may have
    # been applied" signal, so a caller that resent the write duplicated it;
    # an empty object or list parsed to a document whose id was UNSET and was
    # reported as a committed write.
    try:
        payload = json.loads(content)
        if not isinstance(payload, Mapping):
            raise TypeError("the response is not a JSON object")
        document = EnrichedDocument.from_dict(payload)
        if not isinstance(getattr(document, "id", None), str):
            raise ValueError("the document carries no id")
    except (AttributeError, KeyError, TypeError, ValueError) as exc:
        # The write landed; the SDK just cannot report what it did.
        raise _malformed_success_error(
            "document",
            f"{operation} on {target}",
            status_code=status_code,
            content=content,
        ) from exc
    return document


def _put_body(document: EnrichedDocument) -> dict[str, Any]:
    """Serialize a whole document for a PUT, in the casing the service stores."""
    body = document.to_dict()
    # The generated model reads a stored sheet cell's ``"Live"`` as
    # ``"LIVE"``, and the Data Hub rejects the upper-case value with 400 DH9032.
    # Every child create, update and delete PUTs the whole parent, so one saved
    # workspace or insight page on the parent made all of them fail.
    sheets = body.get("sheets")
    if isinstance(sheets, list):
        for sheet in sheets:
            cells = sheet.get("cells") if isinstance(sheet, dict) else None
            if not isinstance(cells, list):
                continue
            for cell in cells:
                if isinstance(cell, dict) and isinstance(cell.get("type"), str):
                    cell["type"] = _sheet_cell_api_type_value(cell["type"])
    return body


class _PlainPatchOperation:
    """One JSON Patch operation the generated ``patch_document`` sends as given.

    The generated operation serializes each item with ``to_dict()``. A sheet
    operation is already plain JSON, and going through the patch models would
    only re-shape it.
    """

    def __init__(self, operation: Mapping[str, Any]) -> None:
        self._operation = dict(operation)

    def to_dict(self) -> dict[str, Any]:
        return self._operation


def _raw_patch_kwargs(
    datahub_api: Any, request: RawJsonPatchWrite, if_match: str | None
) -> dict[str, Any]:
    return {
        "client": datahub_api._client,
        "body": cast(Any, [_PlainPatchOperation(operation) for operation in request.operations]),
        # The generator types the header as an integer; an ETag is a quoted string.
        "if_match": cast(Any, if_match) if if_match is not None else UNSET,
    }


class _StoredCasingBody:
    """The PUT body the generated operation sends, in the casing the service stores.

    The generated operation serializes its body with ``to_dict()``, which is
    where the model upper-cases a sheet cell's type. This hands it the
    corrected dict instead.
    """

    def __init__(self, document: EnrichedDocument) -> None:
        self._body = _put_body(document)

    def to_dict(self) -> dict[str, Any]:
        return self._body


def _put_kwargs(
    datahub_api: Any,
    request: PutDocumentWrite,
    if_match: str | None,
    *,
    document_type: str,
    document_id: str,
) -> dict[str, Any]:
    # The generated PUT declared no If-Match, so every locked document PUT
    # went around the generated layer by hand. The generator now declares the
    # header (tools/generate_sdk/_normalize.py) and the PUT goes through it.
    return {
        "client": datahub_api._client,
        "entity_type_name": document_type,
        "document_id": document_id,
        "body": cast(EnrichedDocument, _StoredCasingBody(request.body)),
        "if_match": if_match if if_match is not None else UNSET,
    }


#: Raised by the generated operation for a status the spec does not list, or for
#: a body its model cannot read. The write's own mapping judges both instead, so
#: a failed PUT fails exactly as it did when it was sent by hand.
def _warn_dropped_precondition(if_match: str | None, document_type: str, document_id: str) -> None:
    if if_match is not None:
        # Only a test fake lacks an HTTP client, but the weaker contract
        # is still stated rather than silent.
        logger.warning(
            "If-Match %r dropped for PUT %s/%s: datahub_api exposes no httpx2 client; "
            "proceeding without optimistic concurrency.",
            if_match,
            document_type,
            document_id,
        )


def _send_once(
    datahub_api: Any,
    request: WriteRequest,
    if_match: str | None,
    *,
    operation: str,
    document_type: str,
    document_id: str,
) -> EnrichedDocument | None:
    if isinstance(request, DeleteDocumentWrite):
        ensure_datahub_success(
            datahub_api.delete_internal_document(
                entity_type_name=document_type, document_id=document_id
            )
        )
        return None
    if isinstance(request, RawJsonPatchWrite) and not _has_http_client(datahub_api):
        request = JsonPatchWrite(_as_generated_operations(request.operations))
    if isinstance(request, JsonPatchWrite):
        return cast(
            EnrichedDocument | None,
            ensure_datahub_success(
                datahub_api.patch_document(
                    entity_type_name=document_type,
                    document_id=document_id,
                    body=list(request.operations),
                    if_match=cast(Any, if_match) if if_match is not None else UNSET,
                )
            ),
        )
    if isinstance(request, PutDocumentWrite) and not _has_http_client(datahub_api):
        _warn_dropped_precondition(if_match, document_type, document_id)
        return cast(
            EnrichedDocument | None,
            ensure_datahub_success(
                datahub_api.update_internal_document(
                    entity_type_name=document_type, document_id=document_id, body=request.body
                )
            ),
        )
    if isinstance(request, PutDocumentWrite):
        kwargs = _put_kwargs(
            datahub_api,
            request,
            if_match,
            document_type=document_type,
            document_id=document_id,
        )
        reply = generated_reply(lambda: _put_document_op.sync_detailed(**kwargs), _datahub_errors)
        return _document_from_reply(
            reply.status_code,
            reply.content,
            operation=operation,
            document_type=document_type,
            document_id=document_id,
        )
    # The sheet PATCH went around the generated operation by hand. It
    # sends the operations as given (_PlainPatchOperation), with the
    # json-patch+json type (P-18, P-19) and the Accept header (P-68) the raw
    # call sent, and the reply's status and body are read here.
    reply = generated_reply(
        lambda: _patch_document_op.sync_detailed(
            document_type, document_id, **_raw_patch_kwargs(datahub_api, request, if_match)
        ),
        _datahub_errors,
    )
    return _document_from_reply(
        reply.status_code,
        reply.content,
        operation=operation,
        document_type=document_type,
        document_id=document_id,
    )


async def _send_once_async(
    datahub_api: Any,
    request: WriteRequest,
    if_match: str | None,
    *,
    operation: str,
    document_type: str,
    document_id: str,
) -> EnrichedDocument | None:
    if isinstance(request, DeleteDocumentWrite):
        ensure_datahub_success(
            await datahub_api.delete_internal_document_async(
                entity_type_name=document_type, document_id=document_id
            )
        )
        return None
    if isinstance(request, RawJsonPatchWrite) and not _has_http_client(datahub_api):
        request = JsonPatchWrite(_as_generated_operations(request.operations))
    if isinstance(request, JsonPatchWrite):
        return cast(
            EnrichedDocument | None,
            ensure_datahub_success(
                await datahub_api.patch_document_async(
                    entity_type_name=document_type,
                    document_id=document_id,
                    body=list(request.operations),
                    if_match=cast(Any, if_match) if if_match is not None else UNSET,
                )
            ),
        )
    if isinstance(request, PutDocumentWrite) and not _has_http_client(datahub_api):
        _warn_dropped_precondition(if_match, document_type, document_id)
        return cast(
            EnrichedDocument | None,
            ensure_datahub_success(
                await datahub_api.update_internal_document_async(
                    entity_type_name=document_type, document_id=document_id, body=request.body
                )
            ),
        )
    if isinstance(request, PutDocumentWrite):
        kwargs = _put_kwargs(
            datahub_api,
            request,
            if_match,
            document_type=document_type,
            document_id=document_id,
        )
        reply = await generated_reply_async(
            lambda: _put_document_op.asyncio_detailed(**kwargs), _datahub_errors
        )
        return _document_from_reply(
            reply.status_code,
            reply.content,
            operation=operation,
            document_type=document_type,
            document_id=document_id,
        )
    reply = await generated_reply_async(
        lambda: _patch_document_op.asyncio_detailed(
            document_type, document_id, **_raw_patch_kwargs(datahub_api, request, if_match)
        ),
        _datahub_errors,
    )
    return _document_from_reply(
        reply.status_code,
        reply.content,
        operation=operation,
        document_type=document_type,
        document_id=document_id,
    )


def _lock_may_be_held(exc: BaseException) -> bool:
    """Whether a failed lock request may still have taken the lock."""
    if isinstance(exc, NetworkError | DeadlineExceededError):
        return bool(getattr(exc, "outcome_unknown", False))
    # Cancellation and interrupts land mid-request, so the answer is unknown.
    return not isinstance(exc, Exception)


def _log_release_failure(
    document_type: str, document_id: str, operation: str, primary: BaseException | None, exc: object
) -> None:
    outcome = "succeeded" if primary is None else f"failed with {type(primary).__name__}"
    logger.warning(
        "Failed to release the document lock on %s/%s after %s %s: %s. The lock may "
        "still be held; call Document.release_lock() to clear it.",
        document_type,
        document_id,
        operation,
        outcome,
        exc,
    )


def release_document_lock(
    datahub_api: Any,
    document_type: str,
    document_id: str,
    *,
    operation: str,
    primary: BaseException | None,
) -> None:
    """Release a document lock without ever replacing the write's own outcome.

    A failed unlock is logged and never raised, and so is a refusal, which the
    service sends back as an error model. A committed write stays a success, and
    a conflict or a network error from the write is what the caller sees.

    Args:
        datahub_api: Data Hub API namespace.
        document_type: Entity type name.
        document_id: Document identifier.
        operation: What the lock was taken for, for the log line.
        primary: The exception the write is already failing with, if any.
    """
    # A bare ``finally: delete_document_lock(...)`` let a network blip on the unlock
    # turn a committed write into a reported failure, and replaced a 412 conflict with the
    # unlock error so ``except ConflictError`` never fired. The unlock's *response* was not
    # checked either: a refusal comes back as an error model rather than an exception, and it
    # was dropped without a word.
    try:
        ensure_datahub_success(
            datahub_api.delete_document_lock(type_=document_type, id=document_id)
        )
    except Exception as exc:  # noqa: BLE001 - the write's outcome must survive the unlock
        _log_release_failure(document_type, document_id, operation, primary, exc)


# Strong references to unlock tasks still running after their caller was
# cancelled; asyncio keeps only weak ones.
_PENDING_RELEASES: set[asyncio.Task[None]] = set()


async def release_document_lock_async(
    datahub_api: Any,
    document_type: str,
    document_id: str,
    *,
    operation: str,
    primary: BaseException | None,
) -> None:
    """Asynchronously release a document lock, finishing even when cancelled.

    A plain ``finally: await unlock()`` does not survive cancellation. A second
    cancel, or a framework whose cancellation is level-triggered (anyio, which
    FastMCP runs on), cancels the unlock itself, and the document stays locked
    for every analyst. The unlock runs in its own task, which belongs to no
    cancel scope, and the caller waits on it through :func:`asyncio.shield`. A
    cancelled caller stops waiting; the unlock still completes on the loop.

    What this cannot cover: an event loop torn down straight after the
    cancellation takes the unlock with it. ``Document.release_lock()`` is the
    recovery path.

    Args:
        datahub_api: Data Hub API namespace.
        document_type: Entity type name.
        document_id: Document identifier.
        operation: What the lock was taken for, for the log line.
        primary: The exception the write is already failing with, if any.
    """
    # A cancelled caller cancelled its own unlock and the document stayed locked.

    async def unlock() -> None:
        try:
            ensure_datahub_success(
                await datahub_api.delete_document_lock_async(type_=document_type, id=document_id)
            )
        except Exception as exc:  # noqa: BLE001 - the write's outcome must survive the unlock
            _log_release_failure(document_type, document_id, operation, primary, exc)

    task = asyncio.ensure_future(unlock())
    _PENDING_RELEASES.add(task)
    task.add_done_callback(_PENDING_RELEASES.discard)
    await asyncio.shield(task)


#: Statuses that say the service does not serve HEAD on the route at all.
_HEAD_UNSUPPORTED = frozenset({405, 501})


def _etag(response: Any, *, operation: str) -> str | None:
    """Return the ETag a precondition HEAD answered with, refusing a rejected read.

    Args:
        response: The detailed response of the document HEAD.
        operation: Short description used in the error text.

    Returns:
        The ETag, or ``None`` when the service sent none or does not serve HEAD.

    Raises:
        DocumentNotFoundError: When the document is gone (404).
        DocumentOperationError: When the HEAD was rejected for another reason.
    """
    detailed = cast(Response[Any], response)
    status = int(detailed.status_code)
    # The status was never read. A HEAD that answered 404 or 400 fell
    # through to the body-version fallback, and the write went out anyway.
    if status in _HEAD_UNSUPPORTED:
        logger.warning(
            "The precondition read for %s answered %s; using the document version instead.",
            operation,
            status,
        )
        return None
    if status >= 400:
        raise _http_status_error(
            "document",
            f"reading the precondition for {operation}",
            status_code=status,
            content=detailed.content,
        )
    return cast(str | None, detailed.headers.get("ETag"))


def locked_write(
    datahub_api: Any,
    *,
    document_type: str,
    document_id: str,
    operation: str,
    read: Callable[[], StateT],
    build: Callable[[StateT, str | None], WriteRequest],
    version_of: Callable[[StateT], int | None] = _no_version,
    precondition: bool = True,
    allow_missing_if_match: bool = False,
) -> LockedWriteResult[StateT]:
    """Run one document write inside one lock window.

    The order is fixed: take the lock, read the ETag, call ``read``, call
    ``build``, send, release. ``read`` runs after the ETag so the precondition
    is never newer than the state the request was built from, and ``build``
    receives that state so nothing computed before the lock, an array index for
    instance, can reach the wire.

    Args:
        datahub_api: Data Hub API namespace.
        document_type: Entity type name.
        document_id: Document identifier.
        operation: Short description used in log lines and error text.
        read: Returns the state the write depends on. Called under the lock.
        build: Turns that state and the precondition value into the request.
            It must not perform I/O.
        version_of: Extracts a logical version from the state, used as the
            precondition on a tenant that sends no ETag.
        precondition: ``False`` skips the ETag read for a write that takes no
            precondition.
        allow_missing_if_match: Retry once without ``If-Match`` after a 412,
            inside the same lock window, with a WARNING.

    Returns:
        The service's document, the state read under the lock, and the
        precondition the write carried.

    Raises:
        DocumentConflictError: When the document changed under the caller.
        DocumentNotFoundError: When the precondition read finds the document gone.
        DocumentOperationError: When the service refused the lock, the
            precondition read or the write.
    """
    # A child write read the parent before the lock, so a colleague's change in between was
    # lost.
    try:
        ensure_datahub_success(
            datahub_api.create_document_lock(type_=document_type, id=document_id)
        )
    except BaseException as exc:
        # A refusal (403, 409) means someone else may own the lock, so it is
        # left alone. A request that may have landed is cleaned up after.
        if _lock_may_be_held(exc):
            release_document_lock(
                datahub_api, document_type, document_id, operation=operation, primary=exc
            )
        raise
    try:
        etag = None
        if precondition:
            etag = _etag(
                datahub_api.headers_for_document_detailed(
                    entity_type_name=document_type, document_id=document_id
                ),
                operation=operation,
            )
        state = read()
        # ``version_of`` runs only when the tenant sent no ETag, so a
        # caller may read the document for it without paying that request on
        # every write.
        if_match, source = _resolve_precondition(
            etag,
            version_of(state) if etag is None else None,
            required=precondition,
            operation=operation,
            document_type=document_type,
            document_id=document_id,
        )
        request = build(state, if_match)
        try:
            document = _send_once(
                datahub_api,
                request,
                if_match,
                operation=operation,
                document_type=document_type,
                document_id=document_id,
            )
        except SVIError as exc:
            if not _may_retry_without_precondition(
                exc, allowed=allow_missing_if_match, if_match=if_match
            ):
                raise
            _warn_retry_without_precondition(operation, document_type, document_id)
            document = _send_once(
                datahub_api,
                request,
                None,
                operation=operation,
                document_type=document_type,
                document_id=document_id,
            )
    except BaseException as exc:
        release_document_lock(
            datahub_api, document_type, document_id, operation=operation, primary=exc
        )
        raise
    release_document_lock(
        datahub_api, document_type, document_id, operation=operation, primary=None
    )
    return LockedWriteResult(document, state, if_match, source)


async def locked_write_async(
    datahub_api: Any,
    *,
    document_type: str,
    document_id: str,
    operation: str,
    read: Callable[[], Awaitable[StateT]],
    build: Callable[[StateT, str | None], WriteRequest],
    version_of: Callable[[StateT], int | None] = _no_version,
    precondition: bool = True,
    allow_missing_if_match: bool = False,
) -> LockedWriteResult[StateT]:
    """Asynchronously run one document write inside one lock window.

    See :func:`locked_write`. ``read`` is awaited; ``build`` stays synchronous
    so both twins share their builders.

    Args:
        datahub_api: Data Hub API namespace.
        document_type: Entity type name.
        document_id: Document identifier.
        operation: Short description used in log lines and error text.
        read: Awaitable returning the state the write depends on.
        build: Turns that state and the precondition value into the request.
        version_of: Extracts a logical version from the state.
        precondition: ``False`` skips the ETag read.
        allow_missing_if_match: Retry once without ``If-Match`` after a 412.

    Returns:
        The service's document, the state read under the lock, and the
        precondition the write carried.

    Raises:
        DocumentConflictError: When the document changed under the caller.
        DocumentNotFoundError: When the precondition read finds the document gone.
        DocumentOperationError: When the service refused the lock, the
            precondition read or the write.
    """
    try:
        ensure_datahub_success(
            await datahub_api.create_document_lock_async(type_=document_type, id=document_id)
        )
    except BaseException as exc:
        if _lock_may_be_held(exc):
            await release_document_lock_async(
                datahub_api, document_type, document_id, operation=operation, primary=exc
            )
        raise
    try:
        etag = None
        if precondition:
            etag = _etag(
                await datahub_api.headers_for_document_detailed_async(
                    entity_type_name=document_type, document_id=document_id
                ),
                operation=operation,
            )
        state = await read()
        # ``version_of`` runs only when the tenant sent no ETag, so a
        # caller may read the document for it without paying that request on
        # every write.
        if_match, source = _resolve_precondition(
            etag,
            version_of(state) if etag is None else None,
            required=precondition,
            operation=operation,
            document_type=document_type,
            document_id=document_id,
        )
        request = build(state, if_match)
        try:
            document = await _send_once_async(
                datahub_api,
                request,
                if_match,
                operation=operation,
                document_type=document_type,
                document_id=document_id,
            )
        except SVIError as exc:
            if not _may_retry_without_precondition(
                exc, allowed=allow_missing_if_match, if_match=if_match
            ):
                raise
            _warn_retry_without_precondition(operation, document_type, document_id)
            document = await _send_once_async(
                datahub_api,
                request,
                None,
                operation=operation,
                document_type=document_type,
                document_id=document_id,
            )
    except BaseException as exc:
        await release_document_lock_async(
            datahub_api, document_type, document_id, operation=operation, primary=exc
        )
        raise
    await release_document_lock_async(
        datahub_api, document_type, document_id, operation=operation, primary=None
    )
    return LockedWriteResult(document, state, if_match, source)
