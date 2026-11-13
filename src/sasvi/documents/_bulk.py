# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Bulk document/link upsert and async-job submission helpers.

These wrap three datahub endpoints that are otherwise reachable only via the
generated facade:

- ``POST /documents/bulk`` creates or updates many documents in one
  synchronous call
- ``POST /links/bulk`` creates or updates many relationship links in one
  synchronous call
- ``POST /admin/asyncJobs`` submits a server-side asynchronous job

The two bulk endpoints return a 200/201 with a mixed success/error result row
per input item; partial failures are surfaced as ``BulkOperationResult`` /
``BulkLinkOperationResult`` instances with a non-``None`` ``.error`` field.
Callers wanting fail-fast semantics can use :func:`raise_on_errors`.
"""

from __future__ import annotations

import json
from collections.abc import Awaitable, Callable, Iterable, Iterator, Mapping, Sequence
from typing import TYPE_CHECKING, Any, Literal, Protocol, TypeVar, cast

import httpx2

from .._errors_build import http_status_error as _http_status_error
from .._errors_build import malformed_success_error as _malformed_success_error
from .._generated.datahub import errors as _datahub_errors
from .._generated.datahub.models.bulk_operation_result import BulkOperationResult as _RawBulkResult
from .._generated.datahub.models.job import Job
from .._generated.datahub.models.job_parameters import JobParameters
from .._generated.datahub.models.link_bulk_operation_result import (
    LinkBulkOperationResult as _RawLinkBulkResult,
)
from .._generated.datahub.models.link_bulk_operation_result_collection import (
    LinkBulkOperationResultCollection,
)
from .._generated.datahub.models.sas_collection import SasCollection

# Defined below this package so sasvi.admin's IndexingJob can subclass it
# without importing sasvi.documents. It stays importable from here.
from .._generated_reply import generated_reply, generated_reply_async
from .._job_handle import JobHandle
from .._service_utils import collection_items
from .._typing import JsonObject
from ..api._namespace import _LazyOp
from ..entities.base import BaseVIEntity
from ..errors import (
    BulkOperationError,
    BulkRequestError,
    DocumentOperationError,
    MalformedResponseError,
    NetworkError,
    ResponseTooLargeError,
    TLSError,
    ensure_datahub_success,
)
from ..handles import RawBackedHandle, raw_get, raw_str

if TYPE_CHECKING:
    from .._generated.datahub.api.async_jobs import create_async_job as _create_job_op
    from .._generated.datahub.api.relationship_links import bulk_upsert_links as _bulk_links_op
else:
    # Imported on first use, so building a client loads none of them.
    _bulk_links_op = _LazyOp("sasvi._generated.datahub.api.relationship_links.bulk_upsert_links")
    _create_job_op = _LazyOp("sasvi._generated.datahub.api.async_jobs.create_async_job")

if TYPE_CHECKING:
    from ..api import DatahubAPI


class _BulkRow(Protocol):
    """The row shape both bulk endpoints return."""

    @property
    def succeeded(self) -> bool:
        """Whether this row's write succeeded."""


ResultT = TypeVar("ResultT", bound=_BulkRow)


_MASKED_CONTENT_ITEM_TYPE = "application/vnd.sas.investigation.data.masked.document+json"


class BulkOperationResult(RawBackedHandle):
    """One row from a bulk document upsert response.

    A row with ``error`` set indicates a per-item failure; the rest of the row
    fields describe which input the failure applies to.
    """

    def __init__(self, raw: _RawBulkResult | Mapping[str, Any]) -> None:
        """Wrap one raw bulk-document result row.

        Args:
            raw: The generated ``BulkOperationResult`` model or a mapping with
                the same fields.
        """
        object.__setattr__(self, "_raw", raw)

    def __repr__(self) -> str:
        """Return a readable representation with id, type, operation, outcome."""
        return (
            f"BulkOperationResult(id={self.id!r}, entity_type={self.entity_type!r}, "
            f"operation={self.operation!r}, succeeded={self.succeeded})"
        )

    @property
    def id(self) -> str | None:
        """Identifier of the document this row applies to."""
        return raw_str(self.raw, "id")

    @property
    def entity_type(self) -> str | None:
        """Entity type name of the document this row applies to."""
        return raw_str(self.raw, "entity_type", "entityType")

    @property
    def operation(self) -> Literal["CREATE", "UPDATE"] | None:
        """Whether the row created or updated the document (``None`` if absent)."""
        value = raw_get(self.raw, "operation")
        if value in ("CREATE", "UPDATE"):
            return cast(Literal["CREATE", "UPDATE"], value)
        return None

    @property
    def error(self) -> JsonObject | None:
        """Per-item error payload, or ``None`` when the row succeeded."""
        value = raw_get(self.raw, "error")
        if value is None:
            return None
        if hasattr(value, "to_dict"):
            return cast(JsonObject, value.to_dict())
        if isinstance(value, Mapping):
            return cast(JsonObject, dict(value))
        return None

    @property
    def succeeded(self) -> bool:
        """Whether this row's document upsert succeeded (no ``error``)."""
        return self.error is None


class BulkLinkOperationResult(RawBackedHandle):
    """One row from a bulk link upsert response."""

    def __init__(self, raw: _RawLinkBulkResult | Mapping[str, Any]) -> None:
        """Wrap one raw bulk-link result row.

        Args:
            raw: The generated ``LinkBulkOperationResult`` model or a mapping
                with the same fields.
        """
        object.__setattr__(self, "_raw", raw)

    def __repr__(self) -> str:
        """Return a readable representation with id, link type, and outcome."""
        return (
            f"BulkLinkOperationResult(id={self.id!r}, "
            f"relationship_type_name={self.relationship_type_name!r}, "
            f"succeeded={self.succeeded})"
        )

    @property
    def id(self) -> str | None:
        """Identifier of the relationship link this row applies to."""
        return raw_str(self.raw, "id")

    @property
    def from_entity_type(self) -> str | None:
        """Entity type name of the link's source document."""
        return raw_str(self.raw, "from_entity_type", "fromEntityType")

    @property
    def from_id(self) -> str | None:
        """Document identifier of the link's source object."""
        return raw_str(self.raw, "from_id", "fromId")

    @property
    def to_entity_type(self) -> str | None:
        """Entity type name of the link's target document."""
        return raw_str(self.raw, "to_entity_type", "toEntityType")

    @property
    def to_id(self) -> str | None:
        """Document identifier of the link's target object."""
        return raw_str(self.raw, "to_id", "toId")

    @property
    def relationship_type_name(self) -> str | None:
        """Name of the relationship type for the link in this row."""
        return raw_str(self.raw, "relationship_type_name", "relationshipTypeName")

    @property
    def operation(self) -> Literal["CREATE", "UPDATE"] | None:
        """Whether the row created or updated the link (``None`` if absent)."""
        value = raw_get(self.raw, "operation")
        if value in ("CREATE", "UPDATE"):
            return cast(Literal["CREATE", "UPDATE"], value)
        return None

    @property
    def error(self) -> JsonObject | None:
        """Per-item error payload, or ``None`` when the row succeeded."""
        value = raw_get(self.raw, "error")
        if value is None:
            return None
        if hasattr(value, "to_dict"):
            return cast(JsonObject, value.to_dict())
        if isinstance(value, Mapping):
            return cast(JsonObject, dict(value))
        return None

    @property
    def succeeded(self) -> bool:
        """Whether this row's link upsert succeeded (no ``error``)."""
        return self.error is None


def bulk_upsert_documents(
    datahub_api: DatahubAPI,
    documents: Iterable[Mapping[str, Any] | BaseVIEntity],
    *,
    masked: bool = False,
    chunk_size: int | None = None,
) -> list[BulkOperationResult]:
    """Bulk create/update documents through ``POST /documents/bulk``.

    A row without a top-level ``id`` is a **create**. A row with one is an
    **update**, and the server is strict about its shape: ``fieldValues`` must
    carry the document's existing audit fields back (``created_at_dttm``,
    ``last_updated_at_dttm``, ``version``, and the entity's primary key), so an
    update is a read-modify-write::

        document = client.documents.get(entity_type_name="person", document_id=doc_id)
        values = dict(document.fields)
        values["last_name"] = "Updated"
        client.documents.bulk_upsert(
            [{"objectTypeName": "person", "id": doc_id, "fieldValues": values}]
        )

    Sending only the changed fields fails per-row with ``DH6916``
    (``"null" is not a valid timestamp value``); putting the primary key in
    ``fieldValues`` without a top-level ``id`` is read as an insert and fails
    with ``DH5118``.

    Args:
        datahub_api: Generated Data Hub API namespace.
        documents: Items to upsert. Each may be a dict (raw VI document
            payload) or a :class:`BaseVIEntity` instance.
        masked: When True, sends the ``Content-Item-Type`` header indicating
            that items are masked-document representations.
        chunk_size: When set (>0), split the input into sequential chunks of
            this many items and POST each as its own request, aggregating all
            result rows (including failures) across chunks. When ``None``
            (default) the entire input is sent in a single request. Note that
            inputs are still buffered one chunk at a time and each chunk is
            fully materialized into one JSON body; the transport's
            ``max_response_bytes`` budget bounds *responses*, so it does not
            bound a chunk's in-flight request size.

    Returns:
        A list of ``BulkOperationResult`` rows in input order. Inspect
        ``.succeeded`` / ``.error`` per row to handle partial failures.

    Raises:
        DocumentOperationError: If ``chunk_size`` is set to a non-positive
            value.
    """
    _validate_chunk_size(chunk_size)
    serialized = (_serialize_document_item(item) for item in documents)
    # Stream the input in fixed-size chunks so a 500k-row upsert is never
    # materialized into one giant in-memory JSON POST body. Keep the rows
    # every earlier chunk confirmed when a later request fails.
    return _run_chunks(
        serialized,
        chunk_size=chunk_size,
        send=lambda chunk: _post_document_chunk(datahub_api, chunk, masked=masked),
        noun="document",
    )


async def bulk_upsert_documents_async(
    datahub_api: DatahubAPI,
    documents: Iterable[Mapping[str, Any] | BaseVIEntity],
    *,
    masked: bool = False,
    chunk_size: int | None = None,
) -> list[BulkOperationResult]:
    """Asynchronously bulk create/update documents through ``POST /documents/bulk``.

    Same chunking, row aggregation and failure semantics as
    :func:`bulk_upsert_documents`, with each chunk's request awaited.

    A row without a top-level ``id`` is a **create**. A row with one is an
    **update**, and the server is strict about its shape: ``fieldValues`` must
    carry the document's existing audit fields back (``created_at_dttm``,
    ``last_updated_at_dttm``, ``version``, and the entity's primary key), so an
    update is a read-modify-write::

        document = await client.documents.get_async(
            entity_type_name="person", document_id=doc_id
        )
        values = dict(document.fields)
        values["last_name"] = "Updated"
        await client.documents.bulk_upsert_async(
            [{"objectTypeName": "person", "id": doc_id, "fieldValues": values}]
        )

    Sending only the changed fields fails per-row with ``DH6916``
    (``"null" is not a valid timestamp value``); putting the primary key in
    ``fieldValues`` without a top-level ``id`` is read as an insert and fails
    with ``DH5118``.

    Args:
        datahub_api: Generated Data Hub API namespace.
        documents: Items to upsert. Each may be a dict (raw VI document
            payload) or a :class:`BaseVIEntity` instance.
        masked: When True, sends the ``Content-Item-Type`` header indicating
            that items are masked-document representations.
        chunk_size: When set (>0), split the input into sequential chunks of
            this many items and POST each as its own request, aggregating all
            result rows (including failures) across chunks. When ``None``
            (default) the entire input is sent in a single request. Note that
            inputs are still buffered one chunk at a time and each chunk is
            fully materialized into one JSON body; the transport's
            ``max_response_bytes`` budget bounds *responses*, so it does not
            bound a chunk's in-flight request size.

    Returns:
        A list of ``BulkOperationResult`` rows in input order. Inspect
        ``.succeeded`` / ``.error`` per row to handle partial failures.

    Raises:
        DocumentOperationError: If ``chunk_size`` is set to a non-positive
            value.
        BulkRequestError: If a request fails or answers with the wrong number
            of rows; the rows confirmed before it are attached as ``completed``.
    """
    _validate_chunk_size(chunk_size)
    serialized = (_serialize_document_item(item) for item in documents)
    # Stream the input in fixed-size chunks so a 500k-row upsert is never
    # materialized into one giant in-memory JSON POST body. Keep the rows
    # every earlier chunk confirmed when a later request fails.
    return await _run_chunks_async(
        serialized,
        chunk_size=chunk_size,
        send=lambda chunk: _post_document_chunk_async(datahub_api, chunk, masked=masked),
        noun="document",
    )


def _post_document_chunk(
    datahub_api: DatahubAPI,
    items: list[dict[str, Any]],
    *,
    masked: bool,
) -> list[BulkOperationResult]:
    body = _wrap_collection("documents", items)
    kwargs: dict[str, Any] = {"body": body}
    if masked:
        kwargs["content_item_type"] = _MASKED_CONTENT_ITEM_TYPE
    response = ensure_datahub_success(datahub_api.bulk_upload_internal_documents(**kwargs))
    return [BulkOperationResult(cast(_RawBulkResult, item)) for item in collection_items(response)]


async def _post_document_chunk_async(
    datahub_api: DatahubAPI,
    items: list[dict[str, Any]],
    *,
    masked: bool,
) -> list[BulkOperationResult]:
    body = _wrap_collection("documents", items)
    kwargs: dict[str, Any] = {"body": body}
    if masked:
        kwargs["content_item_type"] = _MASKED_CONTENT_ITEM_TYPE
    response = ensure_datahub_success(
        await datahub_api.bulk_upload_internal_documents_async(**kwargs)
    )
    return [BulkOperationResult(cast(_RawBulkResult, item)) for item in collection_items(response)]


def bulk_upsert_links(
    datahub_api: DatahubAPI,
    links: Iterable[Mapping[str, Any]],
    *,
    chunk_size: int | None = None,
) -> list[BulkLinkOperationResult]:
    """Bulk create/update relationship links through ``POST /links/bulk``.

    The links are stored straight away but may not reach the search graph
    until the relationship types are reindexed, so search and the network
    view can show the records unlinked. Callers should run a scoped index
    afterwards.

    Args:
        datahub_api: Generated Data Hub API namespace.
        links: Items to upsert. Each is a relationship link payload in the
            Data Hub ``DocumentLink`` shape: ``relationshipTypeName``,
            ``fromObjectTypeName``, ``fromObjectId``, ``toObjectTypeName`` and
            ``toObjectId`` (plus optional ``fieldValues``); an item carrying
            the link ``id`` updates that link. ``"@type": "DocumentLink"`` is
            added when absent.
        chunk_size: When set (>0), split the input into sequential chunks of
            this many items and POST each as its own request, aggregating all
            result rows (including failures) across chunks. When ``None``
            (default) the entire input is sent in a single request. Note that
            inputs are still buffered one chunk at a time and each chunk is
            fully materialized into one JSON body; the transport's
            ``max_response_bytes`` budget bounds *responses*, so it does not
            bound a chunk's in-flight request size.

    Returns:
        A list of ``BulkLinkOperationResult`` rows in input order.

    Raises:
        DocumentOperationError: If ``chunk_size`` is set to a non-positive
            value.
        BulkRequestError: If an item is not a mapping, or a create item (one
            without ``id``) lacks a field the service requires; nothing from
            that item's chunk is sent.
    """
    _validate_chunk_size(chunk_size)
    serialized = (_serialize_link_item(item, index) for index, item in enumerate(links))
    # See bulk_upsert_documents.
    return _run_chunks(
        serialized,
        chunk_size=chunk_size,
        send=lambda chunk: _post_link_chunk(datahub_api, chunk),
        noun="link",
    )


async def bulk_upsert_links_async(
    datahub_api: DatahubAPI,
    links: Iterable[Mapping[str, Any]],
    *,
    chunk_size: int | None = None,
) -> list[BulkLinkOperationResult]:
    """Asynchronously bulk create/update relationship links through ``POST /links/bulk``.

    Same chunking, row aggregation and failure semantics as
    :func:`bulk_upsert_links`, with each chunk's request awaited.

    The links are stored straight away but may not reach the search graph
    until the relationship types are reindexed, so search and the network
    view can show the records unlinked. Callers should run a scoped index
    afterwards.

    Args:
        datahub_api: Generated Data Hub API namespace.
        links: Items to upsert. Each is a relationship link payload in the
            Data Hub ``DocumentLink`` shape: ``relationshipTypeName``,
            ``fromObjectTypeName``, ``fromObjectId``, ``toObjectTypeName`` and
            ``toObjectId`` (plus optional ``fieldValues``); an item carrying
            the link ``id`` updates that link. ``"@type": "DocumentLink"`` is
            added when absent.
        chunk_size: When set (>0), split the input into sequential chunks of
            this many items and POST each as its own request, aggregating all
            result rows (including failures) across chunks. When ``None``
            (default) the entire input is sent in a single request. Note that
            inputs are still buffered one chunk at a time and each chunk is
            fully materialized into one JSON body; the transport's
            ``max_response_bytes`` budget bounds *responses*, so it does not
            bound a chunk's in-flight request size.

    Returns:
        A list of ``BulkLinkOperationResult`` rows in input order.

    Raises:
        DocumentOperationError: If ``chunk_size`` is set to a non-positive
            value.
        BulkRequestError: If an item is not a mapping, or a create item (one
            without ``id``) lacks a field the service requires; nothing from
            that item's chunk is sent.
    """
    _validate_chunk_size(chunk_size)
    serialized = (_serialize_link_item(item, index) for index, item in enumerate(links))
    # See bulk_upsert_documents.
    return await _run_chunks_async(
        serialized,
        chunk_size=chunk_size,
        send=lambda chunk: _post_link_chunk_async(datahub_api, chunk),
        noun="link",
    )


def _link_bulk_client(datahub_api: DatahubAPI) -> Any:
    generated = getattr(datahub_api, "_client", None)
    if generated is None:
        raise DocumentOperationError(
            "Bulk link upserts need the generated Data Hub client",
            remediation="Build the client with SVIClient so client.api.datahub exists.",
        )
    return generated


def _link_chunk_result(response: httpx2.Response) -> list[BulkLinkOperationResult]:
    """Read one bulk link chunk's answer, or raise the failure it reports."""
    if response.status_code not in {200, 201}:
        # The shared status converter keeps the typed subclass, the HTTP
        # status and the server error code. The status in particular has to
        # travel with the error, because _outcome_unknown reads it to decide
        # whether a failed chunk may still have been applied.
        raise _http_status_error(
            "document",
            "upserting the links in bulk",
            status_code=response.status_code,
            content=response.content,
        )
    # The server accepted this write. A body the SDK cannot read means it
    # cannot say which rows landed, not that none did -- and _outcome_unknown
    # does not recognise a JSONDecodeError, so letting one escape told the
    # caller "nothing was applied" and a resend duplicated every link.
    # Only the JSON decode was inside this guard. A body that decoded but
    # did not fit the collection ({}, items: [null]) raised KeyError/TypeError,
    # which _outcome_unknown reads as "known unsent", so the caller was told to
    # resend links the server may already have created.
    try:
        payload = response.json()
        return [
            BulkLinkOperationResult(cast(_RawLinkBulkResult, item))
            for item in collection_items(LinkBulkOperationResultCollection.from_dict(payload))
        ]
    except (AttributeError, KeyError, TypeError, ValueError) as exc:
        raise _malformed_success_error(
            "document",
            "upserting the links in bulk",
            status_code=response.status_code,
            content=response.content,
        ) from exc


def _post_link_chunk(
    datahub_api: DatahubAPI,
    items: list[dict[str, Any]],
) -> list[BulkLinkOperationResult]:
    # The Data Hub definition declares the body as
    # application/vnd.sas.collection, which the server answers with 415.
    # Patch P-64 makes the generated operation send the +json media type
    # the service reads (and P-65 its Accept), so the chunk goes through it.
    generated = _link_bulk_client(datahub_api)
    reply = generated_reply(
        lambda: _bulk_links_op.sync_detailed(
            client=generated, body=_wrap_collection("links", items)
        ),
        _datahub_errors,
    )
    return _link_chunk_result(reply.as_response())


async def _post_link_chunk_async(
    datahub_api: DatahubAPI,
    items: list[dict[str, Any]],
) -> list[BulkLinkOperationResult]:
    # See the sync twin.
    generated = _link_bulk_client(datahub_api)
    reply = await generated_reply_async(
        lambda: _bulk_links_op.asyncio_detailed(
            client=generated, body=_wrap_collection("links", items)
        ),
        _datahub_errors,
    )
    return _link_chunk_result(reply.as_response())


def _outcome_unknown(exc: BaseException) -> bool:
    """Return whether a failed bulk request may still have been applied.

    Args:
        exc: The failure raised while sending the chunk.

    Returns:
        ``True`` when the server may have processed the rows anyway, so
        resending creates could duplicate them.
    """
    if isinstance(exc, NetworkError):
        return exc.outcome_unknown
    if isinstance(exc, TLSError):
        return False
    if isinstance(exc, (MalformedResponseError, ResponseTooLargeError)):
        return True
    status = getattr(exc, "status_code", None)
    if isinstance(status, int):
        return status >= 500
    # A failure with no status never reached a response: local serialization.
    return False


def _run_chunks(
    items: Iterable[dict[str, Any]],
    *,
    chunk_size: int | None,
    send: Callable[[list[dict[str, Any]]], list[ResultT]],
    noun: str,
) -> list[ResultT]:
    """Send items in chunks, keeping what succeeded when a request fails.

    The rows a chunked upsert had already created lived in a local list
    that an exception unwound past, so a caller could not report what had been
    written or resume without risking duplicates. The same call now fails with
    :class:`BulkRequestError`, carrying the confirmed rows and where to resume.

    Args:
        items: Serialized rows to send.
        chunk_size: Rows per request, or ``None`` to send one request.
        send: Callable posting one chunk and returning its result rows.
        noun: Word for the thing being written, used in the message.

    Returns:
        Result rows in input order.

    Raises:
        BulkRequestError: When a request fails, or a response carries fewer
            rows than the chunk it answered.
    """
    completed: list[ResultT] = []
    chunks = _iter_chunks(items, chunk_size) if chunk_size is not None else _single_chunk(items)
    while True:
        try:
            # Serialization is lazy, so a bad row surfaces here — after earlier
            # chunks have already been written.
            chunk = next(chunks)
        except StopIteration:
            break
        except Exception as exc:
            raise _bulk_request_error(
                exc,
                completed=completed,
                item_count=0,
                noun=noun,
            ) from exc
        try:
            rows = send(chunk)
        except Exception as exc:
            raise _bulk_request_error(
                exc,
                completed=completed,
                item_count=len(chunk),
                noun=noun,
            ) from exc
        if len(rows) != len(chunk):
            # The spec promises one row per item, in input order. Fewer rows
            # means the SDK cannot say which inputs were applied.
            raise BulkRequestError(
                f"Bulk {noun} request answered with {len(rows)} row(s) for {len(chunk)} "
                f"item(s) starting at input {len(completed)}; the outcome of that request "
                "is unknown, so do not resend creates blindly.",
                completed=completed,
                input_offset=len(completed),
                item_count=len(chunk),
                outcome_unknown=True,
                failures=[row for row in completed if not row.succeeded],
                raw=rows,
            )
        completed.extend(rows)
    return completed


async def _run_chunks_async(
    items: Iterable[dict[str, Any]],
    *,
    chunk_size: int | None,
    send: Callable[[list[dict[str, Any]]], Awaitable[list[ResultT]]],
    noun: str,
) -> list[ResultT]:
    """Asynchronously send items in chunks; see :func:`_run_chunks`.

    Args:
        items: Serialized rows to send.
        chunk_size: Rows per request, or ``None`` to send one request.
        send: Async callable posting one chunk and returning its result rows.
        noun: Word for the thing being written, used in the message.

    Returns:
        Result rows in input order.

    Raises:
        BulkRequestError: When a request fails, or a response carries fewer
            rows than the chunk it answered.
    """
    completed: list[ResultT] = []
    chunks = _iter_chunks(items, chunk_size) if chunk_size is not None else _single_chunk(items)
    while True:
        try:
            # Serialization is lazy, so a bad row surfaces here — after earlier
            # chunks have already been written.
            chunk = next(chunks)
        except StopIteration:
            break
        except Exception as exc:
            raise _bulk_request_error(
                exc,
                completed=completed,
                item_count=0,
                noun=noun,
            ) from exc
        try:
            rows = await send(chunk)
        except Exception as exc:
            raise _bulk_request_error(
                exc,
                completed=completed,
                item_count=len(chunk),
                noun=noun,
            ) from exc
        if len(rows) != len(chunk):
            # The spec promises one row per item, in input order. Fewer rows
            # means the SDK cannot say which inputs were applied.
            raise BulkRequestError(
                f"Bulk {noun} request answered with {len(rows)} row(s) for {len(chunk)} "
                f"item(s) starting at input {len(completed)}; the outcome of that request "
                "is unknown, so do not resend creates blindly.",
                completed=completed,
                input_offset=len(completed),
                item_count=len(chunk),
                outcome_unknown=True,
                failures=[row for row in completed if not row.succeeded],
                raw=rows,
            )
        completed.extend(rows)
    return completed


def _single_chunk(items: Iterable[dict[str, Any]]) -> Iterator[list[dict[str, Any]]]:
    """Yield the whole input as one chunk (the unchunked request shape), or nothing when empty."""
    # An empty unchunked input sent one empty POST while the chunked
    # path sent none; what the server does with an empty batch is not known.
    chunk = list(items)
    if chunk:
        yield chunk


def _bulk_request_error(
    exc: BaseException,
    *,
    completed: Sequence[Any],
    item_count: int,
    noun: str,
) -> BulkRequestError:
    """Rebuild a failed bulk request as an error the caller can act on."""
    offset = len(completed)
    outcome_unknown = _outcome_unknown(exc)
    span = f"input {offset}" if item_count <= 1 else f"inputs {offset}-{offset + item_count - 1}"
    recovery = (
        "The outcome of that request is unknown: read the records back before resending, "
        "because creates are not idempotent."
        if outcome_unknown
        else f"Nothing in that request was applied; resend from input {offset}."
    )
    return BulkRequestError(
        f"Bulk {noun} request failed at {span} after {offset} row(s) were confirmed: "
        f"{exc}. {recovery}",
        completed=completed,
        input_offset=offset,
        item_count=item_count,
        outcome_unknown=outcome_unknown,
        failures=[row for row in completed if not row.succeeded],
        status_code=getattr(exc, "status_code", None),
        error_code=getattr(exc, "error_code", None),
        details=getattr(exc, "details", ()),
        remediation=getattr(exc, "remediation", None),
    )


def _validate_chunk_size(chunk_size: int | None) -> None:
    # A non-positive chunk size would emit empty POSTs or never make
    # progress; reject it up front with a typed error instead of misbehaving.
    if chunk_size is not None and chunk_size <= 0:
        raise DocumentOperationError(
            f"chunk_size must be a positive integer when set, got {chunk_size!r}"
        )


def _iter_chunks(
    items: Iterable[dict[str, Any]], chunk_size: int
) -> Iterator[list[dict[str, Any]]]:
    # Buffer at most `chunk_size` items at a time so the whole input is
    # never held in memory as a single request body.
    chunk: list[dict[str, Any]] = []
    for item in items:
        chunk.append(item)
        if len(chunk) >= chunk_size:
            yield chunk
            chunk = []
    if chunk:
        yield chunk


def _async_job_body(
    *,
    parameters: Mapping[str, Any],
    tasks: Sequence[Mapping[str, Any]] | None,
    name: str | None,
    description: str | None,
    tags: Sequence[str] | None,
    version: int,
) -> Job:
    """Build the ``POST /admin/asyncJobs`` body, with each task sent as given."""
    job_parameters = JobParameters()
    # JSON-encode non-scalar values so the server receives valid JSON, not a
    # Python repr (``{'deep': True}`` / capital ``True``) that it cannot parse.
    # Scalars pass through as strings as before.
    job_parameters.additional_properties = {
        str(key): (
            value
            if isinstance(value, str)
            else json.dumps(value)
            if isinstance(value, (Mapping, list, tuple, bool))
            else str(value)
        )
        for key, value in dict(parameters).items()
    }
    job = Job(version=version, parameters=job_parameters)
    if name is not None:
        job.name = name
    if description is not None:
        job.description = description
    if tags is not None:
        job.tags = list(tags)
    if tasks is not None:
        # The documented indexing task carries its name inside
        # `parameters`, but the generated `Task` model makes a top-level `name`
        # mandatory, so a faithful task can neither be built nor read back
        # through it. The tasks ride as an additional property, which `to_dict`
        # writes as given.
        job.additional_properties["tasks"] = [dict(task) for task in tasks]
    return job


def _async_job_client(datahub_api: DatahubAPI) -> Any:
    generated = getattr(datahub_api, "_client", None)
    if generated is None:
        raise DocumentOperationError(
            "Async job submission needs the generated Data Hub client",
            remediation="Build the client with SVIClient so client.api.datahub exists.",
        )
    return generated


def _submitted_job(response: httpx2.Response) -> JobHandle:
    """Read the job a ``POST /admin/asyncJobs`` answer describes, or raise its failure."""
    if response.status_code not in {200, 201}:
        raise _http_status_error(
            "document",
            "submitting the async job",
            status_code=response.status_code,
            content=response.content,
        )
    # The job was submitted. An unreadable 201 leaves the SDK unable to
    # name the job, not able to promise it never started.
    try:
        payload = response.json() if response.content else None
    except ValueError as exc:
        raise _malformed_success_error(
            "document",
            "submitting the async job",
            status_code=response.status_code,
            content=response.content,
        ) from exc
    if not isinstance(payload, Mapping):
        raise _malformed_success_error(
            "document",
            "submitting the async job",
            status_code=response.status_code,
            content=response.content,
        )
    # `JobHandle` reads a mapping just as well as the model.
    return JobHandle(dict(payload))


def submit_async_job(
    datahub_api: DatahubAPI,
    *,
    parameters: Mapping[str, Any],
    tasks: Sequence[Mapping[str, Any]] | None = None,
    name: str | None = None,
    description: str | None = None,
    tags: Sequence[str] | None = None,
    version: int = 1,
) -> JobHandle:
    """Submit an async job through ``POST /admin/asyncJobs``.

    A task is a raw ``task`` object as the Data Hub definition documents it,
    for example
    ``{"version": 1, "parameters": {"type": "LOAD_DOCUMENT", "name": "<entity>"}}``.

    Args:
        datahub_api: Generated Data Hub API namespace.
        parameters: Parameters required for the job; passed through as the
            ``parameters`` object on the job payload.
        tasks: Optional per-task payloads, each a raw ``task`` object. A job
            that names no task indexes everything.
        name: Optional human-readable name.
        description: Optional description.
        tags: Optional tags used for later lookup.
        version: Schema version sent on the job payload. Defaults to ``1``.

    Returns:
        A ``JobHandle`` exposing the fields the server returned on
        submission.

    Raises:
        DocumentOperationError: When the server answers without a payload.
    """
    job = _async_job_body(
        parameters=parameters,
        tasks=tasks,
        name=name,
        description=description,
        tags=tags,
        version=version,
    )
    generated = _async_job_client(datahub_api)
    # The generated binding cannot parse a 201 for a job with tasks,
    # because the documented task has no top-level name. The reply's
    # status and body are read here, so the generated operation sends the job.
    reply = generated_reply(
        lambda: _create_job_op.sync_detailed(client=generated, body=job, new="true"),
        _datahub_errors,
    )
    return _submitted_job(reply.as_response())


async def submit_async_job_async(
    datahub_api: DatahubAPI,
    *,
    parameters: Mapping[str, Any],
    tasks: Sequence[Mapping[str, Any]] | None = None,
    name: str | None = None,
    description: str | None = None,
    tags: Sequence[str] | None = None,
    version: int = 1,
) -> JobHandle:
    """Asynchronously submit an async job through ``POST /admin/asyncJobs``.

    Same payload and answer handling as :func:`submit_async_job`.

    A task is a raw ``task`` object as the Data Hub definition documents it,
    for example
    ``{"version": 1, "parameters": {"type": "LOAD_DOCUMENT", "name": "<entity>"}}``.

    Args:
        datahub_api: Generated Data Hub API namespace.
        parameters: Parameters required for the job; passed through as the
            ``parameters`` object on the job payload.
        tasks: Optional per-task payloads, each a raw ``task`` object. A job
            that names no task indexes everything.
        name: Optional human-readable name.
        description: Optional description.
        tags: Optional tags used for later lookup.
        version: Schema version sent on the job payload. Defaults to ``1``.

    Returns:
        A ``JobHandle`` exposing the fields the server returned on
        submission.

    Raises:
        DocumentOperationError: When the server answers without a payload.
    """
    job = _async_job_body(
        parameters=parameters,
        tasks=tasks,
        name=name,
        description=description,
        tags=tags,
        version=version,
    )
    generated = _async_job_client(datahub_api)
    # See the sync twin.
    reply = await generated_reply_async(
        lambda: _create_job_op.asyncio_detailed(client=generated, body=job, new="true"),
        _datahub_errors,
    )
    return _submitted_job(reply.as_response())


def raise_on_errors(
    results: Sequence[BulkOperationResult | BulkLinkOperationResult],
) -> None:
    """Raise ``BulkOperationError`` if any row in ``results`` failed.

    Args:
        results: Output of :func:`bulk_upsert_documents` or
            :func:`bulk_upsert_links`.

    Raises:
        BulkOperationError: With a count of failures and the first error
            payload in the message, when at least one row has
            ``.error is not None``. Every failed row is available on the
            exception's ``failures`` attribute. The class subclasses
            ``DocumentOperationError``, so existing handlers keep working.
    """
    # The exception carried only the first failed row.
    failures = [row for row in results if not row.succeeded]
    if not failures:
        return
    first = failures[0]
    raise BulkOperationError(
        f"Bulk operation reported {len(failures)} of {len(results)} rows failed; "
        f"first failure id={first.id!r} error={first.error!r}",
        failures=failures,
    )


def _serialize_document_item(item: Mapping[str, Any] | BaseVIEntity) -> dict[str, Any]:
    if isinstance(item, BaseVIEntity):
        return cast(dict[str, Any], item.to_vi_dict())
    if isinstance(item, Mapping):
        return dict(item)
    raise DocumentOperationError(
        f"Bulk document item must be a Mapping or BaseVIEntity, got {type(item).__name__}"
    )


_LINK_TYPE = "DocumentLink"
_LINK_CREATE_FIELDS = (
    "fromObjectTypeName",
    "fromObjectId",
    "toObjectTypeName",
    "toObjectId",
)
_LINK_RESULT_ALIASES = {
    "fromEntityType": "fromObjectTypeName",
    "fromId": "fromObjectId",
    "toEntityType": "toObjectTypeName",
    "toId": "toObjectId",
}


def _serialize_link_item(item: Mapping[str, Any], index: int) -> dict[str, Any]:
    if not isinstance(item, Mapping):
        raise DocumentOperationError(
            f"Bulk link item {index} must be a Mapping, got {type(item).__name__}"
        )
    payload = dict(item)
    # The service rejects the whole request with DH9032 "The request is
    # malformed" when any item lacks "@type": "DocumentLink", so every bulk link
    # upsert built from the documented fields failed with no hint why. The
    # single-link create and update paths already add it.
    payload.setdefault("@type", _LINK_TYPE)
    if "id" in payload:
        return payload
    # A create item that names its endpoints with the result-row keys
    # (fromEntityType/fromId/...) or omits one draws the same opaque 400 for
    # every item in the request. Say which item and which fields, before sending.
    missing = [name for name in _LINK_CREATE_FIELDS if not payload.get(name)]
    if not (payload.get("relationshipTypeName") or payload.get("qualifiedTypeName")):
        missing.insert(0, "relationshipTypeName")
    if missing:
        aliases = [
            f"{alias} -> {field}"
            for alias, field in _LINK_RESULT_ALIASES.items()
            if alias in payload
        ]
        hint = f" Rename the result-row keys: {', '.join(aliases)}." if aliases else ""
        raise DocumentOperationError(
            f"Bulk link item {index} is missing {', '.join(missing)}; a link without an "
            f"id is a create and needs relationshipTypeName, {', '.join(_LINK_CREATE_FIELDS)}."
            f"{hint}",
            remediation=(
                "Send each link in the Data Hub DocumentLink shape, or pass the link id "
                "to update an existing link."
            ),
        )
    return payload


def _wrap_collection(name: str, items: list[dict[str, Any]]) -> SasCollection:
    body = SasCollection(name=name)
    body.additional_properties = {"items": items}
    return body
