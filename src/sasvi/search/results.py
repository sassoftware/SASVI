# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Result wrappers for :mod:`sasvi.search` terminals.

This module owns the public result-shape vocabulary: :class:`SearchHit`,
:class:`SearchResults`, :class:`SearchResultRef`, :class:`PathEndpoint`,
:class:`PathResult`, :class:`PathResults`. Each collection supports ``len()``,
iteration and indexing where those make sense, :class:`SearchHit` supports
``Mapping[str, Any]`` access, and the results collections paginate from both
sync and async callers.
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import (
    AsyncIterator,
    Awaitable,
    Callable,
    Iterator,
    Mapping,
)
from dataclasses import dataclass
from datetime import datetime
from typing import TYPE_CHECKING, Any, Literal, NoReturn, TypeAlias, cast

from .._generated.sand.models.centrality_metrics import (
    CentralityMetrics as _GeneratedCentralityMetrics,
)
from .._generated.sand.models.edge import Edge as _GeneratedEdge
from .._generated.sand.models.endpoint import Endpoint as _GeneratedEndpoint
from .._generated.sand.models.error_2 import Error2
from .._generated.sand.models.graph import Graph as _GeneratedGraph
from .._generated.sand.models.graph_counts import GraphCounts as _GeneratedGraphCounts
from .._generated.sand.models.highlighting import Highlighting as _GeneratedHighlighting
from .._generated.sand.models.highlighting_child_entity_highlighting import (
    HighlightingChildEntityHighlighting,
)
from .._generated.sand.models.highlighting_field_highlighting import (
    HighlightingFieldHighlighting,
)
from .._generated.sand.models.highlighting_masked_fields import HighlightingMaskedFields
from .._generated.sand.models.object_identifier import ObjectIdentifier
from .._generated.sand.models.path_collection import PathCollection
from .._generated.sand.models.query_type_and import QueryTypeAnd
from .._generated.sand.models.query_type_compound import QueryTypeCompound
from .._generated.sand.models.query_type_object import QueryTypeObject
from .._generated.sand.models.query_type_or import QueryTypeOr
from .._generated.sand.models.query_type_text import QueryTypeText
from .._generated.sand.models.relationship_style import RelationshipStyle
from .._generated.sand.models.search_response import SearchResponse
from .._generated.sand.models.summary_field import SummaryField
from .._generated.sand.models.vertex import Vertex as _GeneratedVertex
from .._generated.sand.models.vertex_adjacent_by_type import VertexAdjacentByType
from .._generated.sand.models.vertex_degree_by_type import VertexDegreeByType
from .._protocols import AlertLookupProtocol, DocumentLookupProtocol
from .._service_utils import _DEFAULT_PAGE_CAP
from .._typing import JsonObject
from ..errors import IncompleteListingError, MalformedResponseError, SearchOperationError, SVIError
from ..handles import RawBackedHandle, raw_get, raw_str, raw_to_python, unset_to_none

logger = logging.getLogger(__name__)

# How many hits ``SearchResults.hydrate_all_async`` reads at once. A page holds
# up to a few hundred hits, and one read per hit with no bound would open that
# many requests against the tenant in one burst.
_HYDRATE_CONCURRENCY = 8

# The five query shapes SAND echoes back on a response or a highlighting
# result. Named once so callers can narrow it with `isinstance`.
SearchQueryModel: TypeAlias = (
    QueryTypeAnd | QueryTypeCompound | QueryTypeObject | QueryTypeOr | QueryTypeText
)

if TYPE_CHECKING:  # pragma: no cover — avoid circular import at runtime
    from ..alerts import Alert
    from ..documents import Document
    from ._search import Search
    from ._wire import SearchView


def _stop_iteration(
    reason: Literal["repeated_page", "page_cap"],
    *,
    label: str,
    pages: int,
    next_start: int,
    server_total: int | None,
) -> NoReturn:
    """Raise the typed truncation error for a result-object walk.

    These guards used to log a WARNING and stop, so a caller holding a
    plausible-looking list could not tell it apart from a complete one. The
    shared paginator already raises :class:`IncompleteListingError`;
    ``iter_all`` now matches it.

    Args:
        reason: Which guard fired.
        label: The collection being walked.
        pages: Requests made before the walk stopped.
        next_start: Offset the walk stopped at, for resuming.
        server_total: The server's reported total, when it sent one.

    Raises:
        IncompleteListingError: Always; this function does not return.
    """
    messages = {
        "repeated_page": (
            f"{label} iteration stopped at start={next_start}: the server re-served the "
            "previous page instead of advancing, so the results cannot be read to the end."
        ),
        "page_cap": (
            f"{label} iteration stopped after {_DEFAULT_PAGE_CAP} pages without exhausting "
            "the results."
        ),
    }
    raise IncompleteListingError(
        messages[reason],
        reason=reason,
        label=label,
        pages_fetched=pages,
        next_start=next_start,
        server_total=server_total,
    )


# The statuses a service uses to refuse a request it can parse but will not
# serve. 401, 403, 404 and 429 say something else and keep their own error.
_OFFSET_REFUSAL_STATUSES = frozenset({400, 422})


def _offset_refused(
    error: SVIError,
    *,
    label: str,
    pages: int,
    next_start: int,
    server_total: int | None,
) -> IncompleteListingError | None:
    """Build the truncation error for a page the service refused deep into a walk.

    Result objects page by offset, and a search backend caps how deep
    an offset may go. The refusal arrived as ``InvalidSearchQueryError`` for a
    query that had already served a page, with no offset to resume from,
    unlike every other truncation.

    Args:
        error: What the request for the next page raised.
        label: The collection being walked.
        pages: Pages read before the refusal.
        next_start: Offset of the refused page, for resuming.
        server_total: The server's reported total, when it sent one.

    Returns:
        The error to raise from ``error``, or ``None`` when ``error`` is not a
        400 or 422 and must propagate as it is.
    """
    if error.status_code not in _OFFSET_REFUSAL_STATUSES:
        return None
    return IncompleteListingError(
        f"{label} iteration stopped at start={next_start}: the service answered "
        f"{error.status_code} for that page after serving {pages} before it, so the results "
        "cannot be read to the end by offset. Narrow the query and read the rest in slices.",
        reason="server_rejected_offset",
        label=label,
        pages_fetched=pages,
        next_start=next_start,
        server_total=server_total,
    )


def _hit_page_signature(page: SearchResults) -> tuple[object, ...]:
    """Return an identity tuple for a page of hits, for repeat detection.

    Args:
        page: The results page whose hits to fingerprint.

    Returns:
        A tuple of per-hit ``(entity_type_name, document_id)`` identities.
    """
    return tuple(
        (getattr(h, "entity_type_name", None), getattr(h, "document_id", None)) for h in page.items
    )


# ---------------------------------------------------------------------------
# SearchResultRef
# ---------------------------------------------------------------------------


@dataclass(repr=False, eq=False, frozen=True)
class SearchResultRef:
    """Lightweight, persistable reference to a search hit.

    Holds just enough to round-trip back through a search service:
    ``entity_type_name`` + ``document_id`` (plus an optional label). Call
    :meth:`hydrate` to fetch the full bound :class:`~sasvi.documents.Document`
    or :class:`~sasvi.alerts.Alert`.

    A reference is immutable, because its hash is keyed on
    ``entity_type_name`` and ``document_id``. That makes it safe as a dict key
    or a set member, which is how the search-hydration recipe uses it.
    """

    # While the key fields were writable, assigning to one after using the reference as a

    # dict key left the entry unreachable: the dict still held the object and ``ref in mapping``

    # answered ``False``.

    entity_type_name: str
    document_id: str
    label: str | None = None
    _documents: DocumentLookupProtocol | None = None
    _alerts: AlertLookupProtocol | None = None

    def __repr__(self) -> str:
        """Return a debug representation of the reference."""
        return (
            f"SearchResultRef(entity_type_name={self.entity_type_name!r}, "
            f"document_id={self.document_id!r}, label={self.label!r})"
        )

    def __eq__(self, other: object) -> bool:
        """Return whether two references point at the same type/document pair."""
        if not isinstance(other, SearchResultRef):
            return NotImplemented
        return (self.entity_type_name, self.document_id) == (
            other.entity_type_name,
            other.document_id,
        )

    def __hash__(self) -> int:
        """Return a hash keyed on the entity type and document id."""
        return hash((self.entity_type_name, self.document_id))

    def hydrate(self) -> Document | Alert | None:
        """Resolve the reference to a bound document or alert.

        Returns:
            The resolved :class:`~sasvi.documents.Document` (or
            :class:`~sasvi.alerts.Alert` when the reference targets the
            ``alerts`` type), or ``None`` when the object no longer exists.

        Raises:
            SearchOperationError: If the reference was deserialized without a
                bound search service and therefore cannot be hydrated.
        """
        if self._documents is None or self._alerts is None:
            raise SearchOperationError("SearchResultRef is not bound to a search service")
        if self.entity_type_name.lower() == "alerts":
            return self._alerts.get(alert_id=self.document_id)
        return self._documents.get(
            entity_type_name=self.entity_type_name,
            document_id=self.document_id,
        )

    async def hydrate_async(self) -> Document | Alert | None:
        """Asynchronously resolve the reference to a bound document or alert.

        Returns:
            The resolved :class:`~sasvi.documents.Document` (or
            :class:`~sasvi.alerts.Alert` when the reference targets the
            ``alerts`` type), or ``None`` when the object no longer exists.

        Raises:
            SearchOperationError: If the reference was deserialized without a
                bound search service and therefore cannot be hydrated.
        """
        # A reference from an async search had only the sync hydrate,
        # so resolving it blocked the event loop for the whole GET.
        if self._documents is None or self._alerts is None:
            raise SearchOperationError("SearchResultRef is not bound to a search service")
        if self.entity_type_name.lower() == "alerts":
            return await self._alerts.get_async(alert_id=self.document_id)
        return await self._documents.get_async(
            entity_type_name=self.entity_type_name,
            document_id=self.document_id,
        )

    def to_dict(self) -> JsonObject:
        """Return a JSON-serializable snapshot of the search result reference."""
        return {
            "entity_type_name": self.entity_type_name,
            "document_id": self.document_id,
            "label": self.label,
        }


# ---------------------------------------------------------------------------
# SearchHit
# ---------------------------------------------------------------------------


class SearchHit(Mapping[str, Any]):
    """Normalized search hit with Mapping access over its field values.

    A :class:`SearchHit` behaves like a read-only ``dict[str, Any]`` over
    the hit's field values. ``hit["status"]``, ``"status" in hit``,
    ``iter(hit)`` (field names) and ``len(hit)`` (field count) all work. The
    canonical identifiers live on the named attributes:

    * :attr:`entity_type_name`: the SAND entity-type the hit belongs to
    * :attr:`document_id`: the document/alert id within that type
    * :attr:`label`: human-readable label, when SAND surfaced one
    * :attr:`fields`: the raw underlying field dict (kept for advanced use)
    * :attr:`raw`: the raw SAND hit payload

    Hits are equal when their ``(entity_type_name, document_id)`` pair
    matches, regardless of which fields each carries. That pair is read-only;
    ``label``, ``fields`` and ``raw`` are not.
    """

    # See SearchResultRef.

    __slots__ = (
        "_entity_type_name",
        "_document_id",
        "label",
        "fields",
        "raw",
        "_documents",
        "_alerts",
    )

    @property
    def entity_type_name(self) -> str:
        """The SAND entity type this hit belongs to.

        Read-only, because the hash is keyed on it.
        """
        # See SearchResultRef.
        return self._entity_type_name

    @property
    def document_id(self) -> str:
        """The document or alert id within this hit's entity type.

        Read-only, because the hash is keyed on it.
        """
        # See SearchResultRef.
        return self._document_id

    def __init__(
        self,
        *,
        entity_type_name: str,
        document_id: str,
        label: str | None,
        fields: dict[str, Any],
        raw: Any,
        documents: DocumentLookupProtocol,
        alerts: AlertLookupProtocol,
    ) -> None:
        """Bind a normalized hit to the services that can hydrate it.

        Args:
            entity_type_name: SAND entity-type the hit belongs to.
            document_id: Document or alert id within that entity type.
            label: Human-readable label SAND surfaced, or ``None``.
            fields: The hit's field values, exposed via ``Mapping`` access.
            raw: The raw SAND hit payload.
            documents: Document lookup used by :meth:`hydrate` for entities.
            alerts: Alert lookup used by :meth:`hydrate` for the ``alerts`` type.
        """
        self._entity_type_name = entity_type_name
        self._document_id = document_id
        self.label = label
        self.fields = fields
        self.raw = raw
        self._documents = documents
        self._alerts = alerts

    # -- Mapping[str, Any] ----------------------------------------------------

    def __getitem__(self, key: str) -> Any:
        """Return the value of the named field, like ``hit[key]``."""
        return self.fields[key]

    def __iter__(self) -> Iterator[str]:
        """Iterate over the hit's field names."""
        return iter(self.fields)

    def __len__(self) -> int:
        """Return the number of fields carried by the hit."""
        return len(self.fields)

    def __contains__(self, key: object) -> bool:
        """Return whether a field name is present on the hit."""
        return key in self.fields

    # -- Identity-based equality / hashing -----------------------------------

    def __eq__(self, other: object) -> bool:
        """Return whether two hits share the same type/document identity."""
        if not isinstance(other, SearchHit):
            return NotImplemented
        return (self.entity_type_name, self.document_id) == (
            other.entity_type_name,
            other.document_id,
        )

    def __hash__(self) -> int:
        """Return a hash keyed on the entity type and document id."""
        return hash((self.entity_type_name, self.document_id))

    def __repr__(self) -> str:
        """Return a debug representation with the field count."""
        return (
            f"SearchHit(entity_type_name={self.entity_type_name!r}, "
            f"document_id={self.document_id!r}, label={self.label!r}, "
            f"fields={len(self.fields)})"
        )

    # -- Hydration / conversions ---------------------------------------------

    def hydrate(self) -> Document | Alert | None:
        """Resolve this hit to a bound document or alert.

        Returns:
            The resolved :class:`~sasvi.documents.Document` (or
            :class:`~sasvi.alerts.Alert` when the hit targets the ``alerts``
            type), or ``None`` when the object no longer exists.
        """
        if self.entity_type_name.lower() == "alerts":
            return self._alerts.get(alert_id=self.document_id)
        return self._documents.get(
            entity_type_name=self.entity_type_name, document_id=self.document_id
        )

    async def hydrate_async(self) -> Document | Alert | None:
        """Asynchronously resolve this hit to a bound document or alert.

        Returns:
            The resolved :class:`~sasvi.documents.Document` (or
            :class:`~sasvi.alerts.Alert` when the hit targets the ``alerts``
            type), or ``None`` when the object no longer exists.
        """
        # A hit from ``summary_async`` had only the sync hydrate, so the
        # documented async triage loop blocked the event loop on every hit.
        if self.entity_type_name.lower() == "alerts":
            return await self._alerts.get_async(alert_id=self.document_id)
        return await self._documents.get_async(
            entity_type_name=self.entity_type_name, document_id=self.document_id
        )

    def to_ref(self) -> SearchResultRef:
        """Convert the hit into a lightweight reference object."""
        return SearchResultRef(
            entity_type_name=self.entity_type_name,
            document_id=self.document_id,
            label=self.label,
            _documents=self._documents,
            _alerts=self._alerts,
        )

    def to_dict(self) -> JsonObject:
        """Return a JSON-serializable snapshot of the normalized search hit."""
        return {
            "entity_type_name": self.entity_type_name,
            "document_id": self.document_id,
            "label": self.label,
            "fields": raw_to_python(self.fields),
        }

    def raw_dict(self) -> JsonObject:
        """Return the original search-hit payload as plain Python data."""
        return cast(JsonObject, raw_to_python(self.raw))


# ---------------------------------------------------------------------------
# SearchResults — one page of hits with pagination helpers
# ---------------------------------------------------------------------------


class SearchResults:
    """One page of normalized search hits with pagination helpers.

    The wrapper carries enough state to fetch the next page via
    :meth:`next_page` (or :meth:`next_page_async` for async callers), and exposes
    :meth:`iter_all` / :meth:`iter_all_async` for callers who want to walk the
    full result set without hand-rolling the loop.

    Attributes:
        items: The hits in this page (length is at most the requested limit).
        total: Server-estimated total hits across all pages. Falls back to
            ``len(items)`` when the server omitted a hit count.
        server_total: The server-reported hit count (``hitCount``), or ``None``
            when the response omitted it. When present, pagination is exhaustive.
            When ``None``, :attr:`has_next` falls back to a
            page-size heuristic that stops at the first short page.
        offset: Zero-based offset of this page within the full result set.
        limit: Page size used for this request.
        view: Which visualization produced the page, ``"summary"`` or ``"table"``.
        raw: The underlying :class:`SearchResponse` for advanced inspection.
    """

    def __init__(
        self,
        *,
        items: list[SearchHit],
        total: int,
        raw: SearchResponse,
        offset: int = 0,
        limit: int | None = None,
        view: SearchView = "summary",
        source: Search | None = None,
        server_total: int | None = None,
    ) -> None:
        """Assemble one page of hits with the state needed to paginate.

        Args:
            items: The normalized hits in this page.
            total: Best-effort total across all pages (falls back to
                ``len(items)`` when the server omits a count).
            raw: The underlying :class:`SearchResponse` for this page.
            offset: Zero-based offset of this page in the full result set.
            limit: Page size requested; defaults to ``len(items)``.
            view: Which visualization produced the page (``"summary"`` or
                ``"table"``).
            source: The bound :class:`Search` used to fetch further pages.
            server_total: Server-reported ``hitCount`` when present, which makes
                pagination exact.
        """
        # The server's hit count was not kept apart from the ``len(items)`` fallback, so
        # pagination could not trust it.
        self.items = items
        self.total = total
        self.server_total = server_total
        self.raw = raw
        self.offset = offset
        self.limit = limit if limit is not None else len(items)
        self.view: SearchView = view
        self._source = source
        # A total below the rows this page already covers is not a total.
        self._plausible_total = _trusted_total(
            "Search", total=server_total, reached=offset + len(items), warn=True
        )

    def _trusted_total(self) -> int | None:
        """The server's hit count when it is at least what this page covers."""
        return self._plausible_total

    def __iter__(self) -> Iterator[SearchHit]:
        """Iterate over the hits in this page."""
        return iter(self.items)

    def __len__(self) -> int:
        """Return the number of hits in this page."""
        return len(self.items)

    def __bool__(self) -> bool:
        """Return whether this page contains any hits."""
        return bool(self.items)

    def __getitem__(self, index: int) -> SearchHit:
        """Return the hit at the given position within this page."""
        return self.items[index]

    def __repr__(self) -> str:
        """Return a debug representation with returned and total counts."""
        return f"SearchResults(returned={len(self.items)}, total={self.total})"

    def to_refs(self) -> list[SearchResultRef]:
        """Return lightweight references for every hit."""
        return [item.to_ref() for item in self.items]

    def hydrate_all(self) -> list[Document | Alert | None]:
        """Resolve every hit to its bound document or alert wrapper.

        Reads one hit at a time, in hit order, and stops at the first read
        that fails; the hits before it are discarded with the error. The
        async twin :meth:`hydrate_all_async` settles every read first.

        Returns:
            One resolved :class:`~sasvi.documents.Document` or
            :class:`~sasvi.alerts.Alert` per hit, with ``None`` in place of any
            hit whose object no longer exists.

        Raises:
            DocumentOperationError: When a document read fails.
            AlertOperationError: When an alert read fails.
        """
        return [item.hydrate() for item in self.items]

    async def hydrate_all_async(self) -> list[Document | Alert | None]:
        """Asynchronously resolve every hit to its bound document or alert wrapper.

        Reads at most eight hits at once. When a read fails, the rest still
        finish before the first failure in hit order is raised, so no request
        is left running behind the caller.

        Returns:
            One resolved :class:`~sasvi.documents.Document` or
            :class:`~sasvi.alerts.Alert` per hit, in hit order, with ``None`` in
            place of any hit whose object no longer exists.
        """
        # The only way to hydrate a page from async code was the sync
        # method, which made one blocking GET per hit on the event loop thread.
        limiter = asyncio.Semaphore(_HYDRATE_CONCURRENCY)

        async def hydrate_one(item: SearchHit) -> Document | Alert | None:
            async with limiter:
                return await item.hydrate_async()

        settled = await asyncio.gather(
            *(hydrate_one(item) for item in self.items), return_exceptions=True
        )
        resolved: list[Document | Alert | None] = []
        for outcome in settled:
            if isinstance(outcome, BaseException):
                raise outcome
            resolved.append(outcome)
        return resolved

    def to_dict(self) -> JsonObject:
        """Return a JSON-serializable snapshot of the search results page."""
        return {
            "total": self.total,
            "server_total": self.server_total,
            "offset": self.offset,
            "limit": self.limit,
            "view": self.view,
            "items": [item.to_dict() for item in self.items],
        }

    def raw_dict(self) -> JsonObject:
        """Return the original SAND response payload as plain Python data."""
        return cast(JsonObject, raw_to_python(self.raw))

    # -- Pagination ----------------------------------------------------------

    @property
    def has_next(self) -> bool:
        """Whether at least one more page is likely available.

        When the server reported a hit count, the answer is exact. In that case
        a short page does not end iteration early, and a page that lands exactly
        on the last hit does not trigger an extra request. Without a server hit
        count, this falls back to the page-size heuristic, where a short page is
        assumed final.
        """
        # See __init__. An implausible total is ignored.
        if not self.items:
            return False
        trusted = self._trusted_total()
        if trusted is not None:
            return self.offset + len(self.items) < trusted
        # No server total: heuristic — a short page is assumed final.
        return len(self.items) >= self.limit

    def next_page(self) -> SearchResults | None:
        """Fetch the next page synchronously, or ``None`` when exhausted."""
        if not self.has_next or self._source is None:
            return None
        method = self._source.summary if self.view == "summary" else self._source.table
        # Advance by the hits actually consumed, not the requested
        # limit — a short non-final page must not skip the gap.
        return method(start=self.offset + len(self.items), limit=self.limit)

    async def next_page_async(self) -> SearchResults | None:
        """Fetch the next page asynchronously, or ``None`` when exhausted."""
        if not self.has_next or self._source is None:
            return None
        amethod = self._source.summary_async if self.view == "summary" else self._source.table_async
        return await amethod(start=self.offset + len(self.items), limit=self.limit)

    def iter_all(self) -> Iterator[SearchHit]:
        """Yield every hit across all pages starting from this one.

        When the server reports a hit count (see :attr:`server_total`), the
        walk runs to that count and a short page does not end it. Without one,
        it stops at the first short page. A WARNING is logged when the walk
        ends before the reported total; a server-side count can include rows
        the caller may not see, so that alone is not proof of a broken read.

        Yields:
            Every hit across every page, starting from this one.

        Raises:
            IncompleteListingError: When the server stops advancing, the page
                cap is reached, or the service refuses a page after the first
                with a 400 or 422, so the results cannot be read to the end.
                The offset to resume from is on the error.
            SearchOperationError: When SAND rejects a page request outright.
        """
        # See __init__. A page refused deep into a listing lost how far the walk got.
        # See _walk_pages.
        yield from _walk_pages(
            self,
            label="Search",
            noun="hits",
            offset_of=lambda page: page.offset,
            total_of=lambda page: page._trusted_total(),
            signature_of=_hit_page_signature,
            next_of=lambda page: page.next_page(),
        )

    async def iter_all_async(self) -> AsyncIterator[SearchHit]:
        """Asynchronously yield every hit across all pages.

        Same completeness contract as :meth:`iter_all`.

        Yields:
            Every hit across every page, starting from this one.

        Raises:
            IncompleteListingError: When the server stops advancing, the page
                cap is reached, or the service refuses a page after the first
                with a 400 or 422, so the results cannot be read to the end.
            SearchOperationError: When SAND rejects a page request outright.
        """
        # See iter_all.
        async for item in _walk_pages_async(
            self,
            label="Search",
            noun="hits",
            offset_of=lambda page: page.offset,
            total_of=lambda page: page._trusted_total(),
            signature_of=_hit_page_signature,
            next_of=lambda page: page.next_page_async(),
        ):
            yield item


# ---------------------------------------------------------------------------
# PathEndpoint / PathResult / PathResults
# ---------------------------------------------------------------------------


class PathEndpoint(RawBackedHandle):
    """Normalized vertex/edge endpoint within a returned path."""

    def __init__(self, raw: Any) -> None:
        """Wrap a single raw SAND path endpoint (vertex or edge)."""
        object.__setattr__(self, "_raw", raw)

    @property
    def endpoint_type(self) -> str | None:
        """Whether this endpoint is a ``"vertex"`` or an ``"edge"``."""
        return raw_str(self.raw, "endpointType", default=None)

    @property
    def type(self) -> str | None:
        """SAND entity-type (for a vertex) or relationship type (for an edge)."""
        return raw_str(self.raw, "type", default=None)

    @property
    def id(self) -> str | None:
        """The endpoint's object id within its type."""
        return raw_str(self.raw, "id", default=None)

    @property
    def label(self) -> str | None:
        """Human-readable label SAND attached to the endpoint, if any."""
        return raw_str(self.raw, "label", default=None)

    @property
    def type_label(self) -> str | None:
        """Display label for the endpoint's type, if SAND supplied one."""
        return raw_str(self.raw, "typeLabel", default=None)

    @property
    def subtype(self) -> str | None:
        """Relationship subtype for an edge endpoint, if any."""
        return raw_str(self.raw, "subtype", default=None)

    @property
    def valid_from(self) -> datetime | None:
        """Bitemporal validity start of the endpoint, if versioned.

        Raises:
            MalformedResponseError: When SAND sent a value that is not an ISO
                8601 timestamp.
        """
        return self._timestamp("validFrom")

    @property
    def valid_to(self) -> datetime | None:
        """Bitemporal validity end of the endpoint, if versioned.

        Raises:
            MalformedResponseError: When SAND sent a value that is not an ISO
                8601 timestamp.
        """
        return self._timestamp("validTo")

    def _timestamp(self, key: str) -> datetime | None:
        # This answered the raw string while Vertex and Edge answer a
        # datetime for the same field, so code handling the same vertex from
        # around_graph and from a path had to branch on the type.
        value = raw_str(self.raw, key, default=None)
        if value is None:
            return None
        try:
            return datetime.fromisoformat(value)
        except ValueError as exc:
            raise MalformedResponseError(
                f"Path endpoint {key} {value!r} is not an ISO 8601 timestamp"
            ) from exc

    @property
    def is_edge(self) -> bool:
        """Whether this endpoint is an edge rather than a vertex."""
        return (self.endpoint_type or "").lower() == "edge"

    @property
    def connected_endpoints(self) -> list[JsonObject]:
        """For an edge, the raw endpoints it connects; empty for a vertex."""
        if not self.is_edge:
            return []
        endpoints = raw_get(self.raw, "endpoints", default=[])
        if not isinstance(endpoints, list):
            return []
        return cast(list[JsonObject], raw_to_python(endpoints))

    def to_dict(self) -> JsonObject:
        """Return a JSON-serializable snapshot of the endpoint wrapper."""
        return cast(JsonObject, self.raw_dict())

    def __repr__(self) -> str:
        """Return a debug representation tagged as a vertex or an edge."""
        if self.is_edge:
            edge_label = self.label or self.subtype or self.type or "edge"
            return f"PathEdge(label={edge_label!r})"
        object_type = self.type or "object"
        object_id = self.id or "?"
        if self.label:
            return f"PathVertex(type={object_type!r}, id={object_id!r}, label={self.label!r})"
        return f"PathVertex(type={object_type!r}, id={object_id!r})"


class PathResult(RawBackedHandle):
    """Normalized path wrapper.

    The endpoints sequence is ordered as SAND emitted it. Use :attr:`head`
    for the first vertex (the path's seed) and :attr:`tail` for the last.
    """

    def __init__(self, *, endpoints: list[PathEndpoint], raw: Any) -> None:
        """Wrap a path as its ordered ``endpoints`` plus the raw SAND payload.

        Args:
            endpoints: Vertices and edges in the order SAND emitted them.
            raw: The raw SAND path payload backing this wrapper.
        """
        self.endpoints = endpoints
        object.__setattr__(self, "_raw", raw)

    def __iter__(self) -> Iterator[PathEndpoint]:
        """Iterate over the path's endpoints in traversal order."""
        return iter(self.endpoints)

    def __len__(self) -> int:
        """Return the number of endpoints (vertices plus edges)."""
        return len(self.endpoints)

    def __getitem__(self, index: int) -> PathEndpoint:
        """Return the endpoint at the given position along the path."""
        return self.endpoints[index]

    @property
    def vertices(self) -> list[PathEndpoint]:
        """The vertex endpoints of the path, in traversal order."""
        return [endpoint for endpoint in self.endpoints if not endpoint.is_edge]

    @property
    def edges(self) -> list[PathEndpoint]:
        """The edge endpoints connecting the path's vertices."""
        return [endpoint for endpoint in self.endpoints if endpoint.is_edge]

    @property
    def head(self) -> PathEndpoint | None:
        """First vertex in the path (the seed object SAND started from)."""
        vertices = self.vertices
        return vertices[0] if vertices else None

    @property
    def tail(self) -> PathEndpoint | None:
        """Last vertex in the path (where SAND ended the traversal)."""
        vertices = self.vertices
        return vertices[-1] if vertices else None

    def to_dict(self) -> JsonObject:
        """Return a JSON-serializable snapshot of the path wrapper."""
        return cast(JsonObject, self.raw_dict())

    def __repr__(self) -> str:
        """Return a compact ``head -> [edge] -> tail`` rendering of the path."""
        parts: list[str] = []
        for endpoint in self.endpoints:
            if endpoint.is_edge:
                parts.append(f"[{endpoint.label or endpoint.subtype or endpoint.type or 'edge'}]")
            else:
                parts.append(endpoint.label or endpoint.id or endpoint.type or "object")
        return f"Path({' -> '.join(parts)})"


def _warn_short_of_total(label: str, noun: str, *, reached: int, expected: int | None) -> None:
    """Warn when a walk ended before the total the server reported.

    Args:
        label: The collection being walked.
        noun: What the rows are called in the message.
        reached: The offset the walk ended at.
        expected: The server's reported total, when it sent one.
    """
    # This compared the rows yielded by one walk with the total of the
    # whole collection, so a walk that started past offset zero always warned.
    if expected is not None and reached < expected:
        logger.warning(
            "%s iteration ended at offset %s of %s server-reported %s; results may be truncated.",
            label,
            reached,
            expected,
            noun,
        )


def _trusted_total(label: str, *, total: int | None, reached: int, warn: bool) -> int | None:
    """Return the server's total when it is at least what the page already covers.

    Args:
        label: The collection being paged.
        total: The total the server reported, if any.
        reached: Offset of the row after this page.
        warn: Whether to log when the total is discarded.

    Returns:
        ``total`` when plausible, else ``None`` so paging falls back to the
        page-size rule.
    """
    # A total below the rows already read was trusted and ended the
    # walk at page one without a word; the shared paginator warns and falls
    # back to the short-page rule on the same input.
    if total is None or total >= reached:
        return total
    if warn:
        logger.warning(
            "%s page reported a total of %s below the %s rows it has already covered; "
            "falling back to the short-page rule.",
            label,
            total,
            reached,
        )
    return None


def _walk_pages(
    first: Any,
    *,
    label: str,
    noun: str,
    offset_of: Callable[[Any], int],
    total_of: Callable[[Any], int | None],
    signature_of: Callable[[Any], tuple[object, ...]],
    next_of: Callable[[Any], Any | None],
) -> Iterator[Any]:
    """Walk result pages with the progress guards every result object shares.

    Args:
        first: The page to start from.
        label: The collection being walked, for messages.
        noun: What the rows are called in the short-of-total warning.
        offset_of: Reads a page's zero-based offset.
        total_of: Reads the server total a page carries, if trusted.
        signature_of: Fingerprints a page for repeat detection.
        next_of: Fetches the page after the given one, or ``None``.

    Yields:
        Every item of every page, in order.

    Raises:
        IncompleteListingError: When the server stops advancing, the page cap
            is reached, or the service refuses a page after the first.
    """
    # SearchResults and PathResults each carried a sync and an async
    # copy of this loop, and policy fixes had to be ported by hand to four
    # places; two of them had already drifted. Page cap and repeated
    # page detection. A repeated page is detected with or without a
    # total. A refused page keeps the offset to resume from.
    page: Any | None = first
    pages = 0
    yielded = 0
    base = offset_of(first)
    expected = total_of(first)
    prev_sig: tuple[object, ...] | None = None
    while page is not None:
        pages += 1
        if pages > _DEFAULT_PAGE_CAP:
            _stop_iteration(
                "page_cap",
                label=label,
                pages=pages,
                next_start=offset_of(page),
                server_total=total_of(page),
            )
        sig = signature_of(page)
        if sig and sig == prev_sig:
            _stop_iteration(
                "repeated_page",
                label=label,
                pages=pages,
                next_start=offset_of(page),
                server_total=total_of(page),
            )
        prev_sig = sig
        yield from page.items
        yielded += len(page.items)
        resume_at = offset_of(page) + len(page.items)
        reported = total_of(page)
        try:
            page = next_of(page)
        except SVIError as exc:
            refused = _offset_refused(
                exc, label=label, pages=pages, next_start=resume_at, server_total=reported
            )
            if refused is None:
                raise
            raise refused from exc
    _warn_short_of_total(label, noun, reached=base + yielded, expected=expected)


async def _walk_pages_async(
    first: Any,
    *,
    label: str,
    noun: str,
    offset_of: Callable[[Any], int],
    total_of: Callable[[Any], int | None],
    signature_of: Callable[[Any], tuple[object, ...]],
    next_of: Callable[[Any], Awaitable[Any | None]],
) -> AsyncIterator[Any]:
    """Async twin of :func:`_walk_pages`; see it for the contract.

    Args:
        first: The page to start from.
        label: The collection being walked, for messages.
        noun: What the rows are called in the short-of-total warning.
        offset_of: Reads a page's zero-based offset.
        total_of: Reads the server total a page carries, if trusted.
        signature_of: Fingerprints a page for repeat detection.
        next_of: Awaits the page after the given one, or ``None``.

    Yields:
        Every item of every page, in order.

    Raises:
        IncompleteListingError: When the server stops advancing, the page cap
            is reached, or the service refuses a page after the first.
    """
    # See _walk_pages.
    page: Any | None = first
    pages = 0
    yielded = 0
    base = offset_of(first)
    expected = total_of(first)
    prev_sig: tuple[object, ...] | None = None
    while page is not None:
        pages += 1
        if pages > _DEFAULT_PAGE_CAP:
            _stop_iteration(
                "page_cap",
                label=label,
                pages=pages,
                next_start=offset_of(page),
                server_total=total_of(page),
            )
        sig = signature_of(page)
        if sig and sig == prev_sig:
            _stop_iteration(
                "repeated_page",
                label=label,
                pages=pages,
                next_start=offset_of(page),
                server_total=total_of(page),
            )
        prev_sig = sig
        for item in page.items:
            yield item
        yielded += len(page.items)
        resume_at = offset_of(page) + len(page.items)
        reported = total_of(page)
        try:
            page = await next_of(page)
        except SVIError as exc:
            refused = _offset_refused(
                exc, label=label, pages=pages, next_start=resume_at, server_total=reported
            )
            if refused is None:
                raise
            raise refused from exc
    _warn_short_of_total(label, noun, reached=base + yielded, expected=expected)


def _path_page_signature(page: PathResults) -> tuple[object, ...]:
    """Return an identity tuple for a page of paths, for repeat detection.

    A ``PathResult`` carries no id of its own: it is an ordered sequence of
    endpoints. Two paths between the same pair of nodes through different edges
    are different paths, so the fingerprint keeps endpoint order.

    Args:
        page: The paths page to fingerprint.

    Returns:
        A tuple of per-path endpoint identity tuples.
    """
    return tuple(
        tuple((endpoint.endpoint_type, endpoint.type, endpoint.id) for endpoint in path.endpoints)
        for path in page.items
    )


# Type for the bound pagination fetcher used by PathResults.
_PathFetcher = Any  # callable returning PathResults | None
_APathFetcher = Any  # async callable returning Awaitable[PathResults | None]


class PathResults(RawBackedHandle):
    """Collection wrapper for normalized path results with pagination."""

    def __init__(
        self,
        *,
        items: list[PathResult],
        count: int | None,
        start: int | None,
        limit: int | None,
        raw: PathCollection,
        next_fetcher: _PathFetcher | None = None,
        anext_fetcher: _APathFetcher | None = None,
    ) -> None:
        """Assemble a page of paths with the fetchers needed to paginate.

        Args:
            items: The paths in this page.
            count: Total number of paths reported across all pages, or ``None``
                when the server did not report a total.
            start: Zero-based offset of this page, or ``None`` if unknown.
            limit: Page size used for this request, or ``None`` if unbounded.
            raw: The underlying :class:`PathCollection` payload.
            next_fetcher: Bound callable that fetches the next page
                synchronously, or ``None`` when pagination is unavailable.
            anext_fetcher: Async counterpart of ``next_fetcher``.
        """
        self.items = items
        self.count = count
        self.start = start
        self.limit = limit
        object.__setattr__(self, "_raw", raw)
        self._next_fetcher = next_fetcher
        self._anext_fetcher = anext_fetcher
        # A count below the rows this page already covers is not a count.
        self._plausible_count = _trusted_total(
            "Path", total=count, reached=(start or 0) + len(items), warn=True
        )

    def _trusted_total(self) -> int | None:
        """The server's path count when it is at least what this page covers."""
        return self._plausible_count

    def __iter__(self) -> Iterator[PathResult]:
        """Iterate over the paths in this page."""
        return iter(self.items)

    def __len__(self) -> int:
        """Return the number of paths in this page."""
        return len(self.items)

    def __getitem__(self, index: int) -> PathResult:
        """Return the path at the given position within this page."""
        return self.items[index]

    def to_dict(self) -> JsonObject:
        """Return a JSON-serializable snapshot of the path-results wrapper."""
        return cast(JsonObject, self.raw_dict())

    def __repr__(self) -> str:
        """Return a debug representation with the total and page counts."""
        return f"PathResults(count={self.count}, items={len(self.items)})"

    # -- Pagination ----------------------------------------------------------

    @property
    def has_next(self) -> bool:
        """Whether at least one more page is available."""
        if not self.items or self.limit is None:
            return False
        offset = self.start or 0
        # A reported total decides, and it decides in both directions.
        # This used to fall through to ``len(items) >= limit`` even when the
        # server said rows remained, so a short page ended the walk and the
        # rest of the collection was lost without a word. That is the rule
        # _Walk.advance and SearchResults.has_next already follow: a total is a
        # reason to keep reading, never a reason to stop early.
        #
        # When the server omits the count (``None``) there is nothing to
        # follow, so fall back to the full-page heuristic. The code before that
        # coerced an omitted count to 0, so ``offset + limit >= 0`` was always
        # true and pagination stopped after page one.
        # An implausible count is ignored.
        trusted = self._trusted_total()
        if trusted is not None:
            return offset + len(self.items) < trusted
        return len(self.items) >= self.limit

    def _next_offset(self) -> int:
        """The offset to request for the page after this one.

        This advanced by the requested ``limit`` rather than the rows
        actually returned, so a short page that was not the last one skipped
        the gap between them. ``SearchResults.next_page`` was corrected the
        same way.

        Returns:
            The zero-based offset of the next unread row.
        """
        return (self.start or 0) + len(self.items)

    def next_page(self) -> PathResults | None:
        """Fetch the next page synchronously, or ``None`` when exhausted.

        Returns:
            The next page, or ``None`` when no page follows.

        Raises:
            SearchOperationError: If more pages exist and this result can only
                be continued asynchronously.
        """
        if not self.has_next:
            return None
        if self._next_fetcher is None:
            # A page that can only be continued asynchronously used to
            # answer None here, which reads as "no more pages".
            if self._anext_fetcher is not None:
                raise SearchOperationError(
                    "These path results only have an async fetcher; use next_page_async() "
                    "or iter_all_async()"
                )
            return None
        return cast(PathResults | None, self._next_fetcher(start=self._next_offset()))

    async def next_page_async(self) -> PathResults | None:
        """Fetch the next page asynchronously, or ``None`` when exhausted.

        Returns:
            The next page, or ``None`` when no page follows.

        Raises:
            SearchOperationError: If more pages exist and this result can only
                be continued synchronously.
        """
        if not self.has_next:
            return None
        if self._anext_fetcher is None:
            # See next_page(). A sync-only page says so.
            if self._next_fetcher is not None:
                raise SearchOperationError(
                    "These path results only have a sync fetcher; use next_page() or iter_all()"
                )
            return None
        coro = self._anext_fetcher(start=self._next_offset())
        return cast(PathResults | None, await cast(Awaitable[Any], coro))

    def iter_all(self) -> Iterator[PathResult]:
        """Yield every path across all pages starting from this one.

        Same completeness contract as :meth:`SearchResults.iter_all`, with the
        server's ``count`` in place of its hit count.

        Yields:
            Every path across every page, starting from this one.

        Raises:
            IncompleteListingError: When the server stops advancing, the page
                cap is reached, or the service refuses a page after the first
                with a 400 or 422, so the paths cannot be read to the end.
                The offset to resume from is on the error.
            SearchOperationError: When SAND rejects a page request outright.
        """
        # A page refused deep into a listing lost how far the walk got.
        # This walk had neither a page cap nor repeat detection, and it said
        # nothing when it ended short of the total. See _walk_pages.
        yield from _walk_pages(
            self,
            label="Path",
            noun="paths",
            offset_of=lambda page: page.start or 0,
            total_of=lambda page: page._trusted_total(),
            signature_of=_path_page_signature,
            next_of=lambda page: page.next_page(),
        )

    async def iter_all_async(self) -> AsyncIterator[PathResult]:
        """Asynchronously yield every path across all pages.

        Yields:
            Every path across every page, starting from this one.

        Raises:
            IncompleteListingError: When the server stops advancing, the page
                cap is reached, or the service refuses a page after the first
                with a 400 or 422, so the paths cannot be read to the end.
            SearchOperationError: When SAND rejects a page request outright.
        """
        # See iter_all.
        async for item in _walk_pages_async(
            self,
            label="Path",
            noun="paths",
            offset_of=lambda page: page.start or 0,
            total_of=lambda page: page._trusted_total(),
            signature_of=_path_page_signature,
            next_of=lambda page: page.next_page_async(),
        ):
            yield item


# ---------------------------------------------------------------------------
# Graph result wrappers (around_graph / expand_graph terminals)
# ---------------------------------------------------------------------------


class GraphCounts:
    """Vertex / edge counts attached to a :class:`GraphResult`."""

    __slots__ = ("_raw",)

    def __init__(self, raw: _GeneratedGraphCounts) -> None:
        """Wrap the generated SAND ``GraphCounts`` model."""
        object.__setattr__(self, "_raw", raw)

    @property
    def raw(self) -> _GeneratedGraphCounts:
        """The underlying generated SAND ``GraphCounts`` model."""
        return cast(_GeneratedGraphCounts, object.__getattribute__(self, "_raw"))

    @property
    def vertices(self) -> int | None:
        """Number of vertices in the graph, or ``None`` when not reported."""
        return unset_to_none(self.raw.vertices)

    @property
    def edges(self) -> int | None:
        """Number of edges in the graph, or ``None`` when not reported."""
        return unset_to_none(self.raw.edges)

    def to_dict(self) -> JsonObject:
        """Return the counts as a plain ``{"vertices": ..., "edges": ...}`` dict."""
        return cast(JsonObject, raw_to_python(self.raw.to_dict()))

    def __repr__(self) -> str:
        """Return a debug representation with the vertex and edge counts."""
        return f"GraphCounts(vertices={self.vertices}, edges={self.edges})"


class Vertex:
    """Normalized graph vertex returned by graph terminals.

    Wraps the generated SAND ``Vertex`` model with clean ``X | None`` field
    types so IDE autocomplete and ``repr()`` stay readable. Drop down to
    :attr:`raw` for any SAND attribute not exposed as a typed property.
    """

    __slots__ = ("_raw",)

    def __init__(self, raw: _GeneratedVertex) -> None:
        """Wrap the generated SAND ``Vertex`` model."""
        object.__setattr__(self, "_raw", raw)

    @property
    def raw(self) -> _GeneratedVertex:
        """The underlying generated SAND ``Vertex`` model."""
        return cast(_GeneratedVertex, object.__getattribute__(self, "_raw"))

    @property
    def id(self) -> str | None:
        """The vertex's object id within its entity type."""
        return unset_to_none(self.raw.id)

    @property
    def type_name(self) -> str | None:
        """SAND entity-type name (the generated model calls this ``type_``)."""
        return unset_to_none(self.raw.type_)

    @property
    def type_label(self) -> str | None:
        """Display label for the vertex's entity type, if supplied."""
        return unset_to_none(self.raw.type_label)

    @property
    def label(self) -> str | None:
        """Human-readable label for the vertex, if SAND supplied one."""
        return unset_to_none(self.raw.label)

    @property
    def compound_values(self) -> list[str]:
        """The vertex's compound (multi-part identity) values, if any."""
        value = unset_to_none(self.raw.compound_values)
        return list(value) if value is not None else []

    @property
    def attachments_count(self) -> int | None:
        """Number of attachments on the underlying object, if reported."""
        return unset_to_none(self.raw.attachments_count)

    @property
    def adjacent(self) -> int | None:
        """Count of adjacent vertices reachable in one hop, if reported."""
        return unset_to_none(self.raw.adjacent)

    @property
    def degree(self) -> int | None:
        """Total number of edges incident to the vertex, if reported."""
        return unset_to_none(self.raw.degree)

    @property
    def adjacent_by_type(self) -> VertexAdjacentByType | None:
        """Breakdown of adjacent-vertex counts keyed by entity type."""
        return unset_to_none(self.raw.adjacent_by_type)

    @property
    def degree_by_type(self) -> VertexDegreeByType | None:
        """Breakdown of the vertex's degree keyed by relationship type."""
        return unset_to_none(self.raw.degree_by_type)

    @property
    def fields(self) -> list[SummaryField]:
        """The summary fields SAND returned for the vertex."""
        value = unset_to_none(self.raw.fields)
        return list(value) if value is not None else []

    @property
    def valid_from(self) -> datetime | None:
        """Bitemporal validity start of the vertex, if versioned."""
        return unset_to_none(self.raw.valid_from)

    @property
    def valid_to(self) -> datetime | None:
        """Bitemporal validity end of the vertex, if versioned."""
        return unset_to_none(self.raw.valid_to)

    @property
    def selected(self) -> bool | None:
        """Whether SAND flagged this vertex as part of the selection."""
        return unset_to_none(self.raw.selected)

    def to_dict(self) -> JsonObject:
        """Return the vertex as a plain-Python dict of its SAND fields."""
        return cast(JsonObject, raw_to_python(self.raw.to_dict()))

    def __eq__(self, other: object) -> bool:
        """Return whether two vertices share the same type/id identity."""
        if not isinstance(other, Vertex):
            return NotImplemented
        return (self.type_name, self.id) == (other.type_name, other.id)

    def __hash__(self) -> int:
        """Return a hash keyed on the vertex's type and id."""
        return hash((self.type_name, self.id))

    def __repr__(self) -> str:
        """Return a debug representation with id, type, label, and degree."""
        return (
            f"Vertex(id={self.id!r}, type={self.type_name!r}, "
            f"label={self.label!r}, degree={self.degree})"
        )


class Edge:
    """Normalized graph edge returned by graph terminals."""

    __slots__ = ("_raw",)

    def __init__(self, raw: _GeneratedEdge) -> None:
        """Wrap the generated SAND ``Edge`` model."""
        object.__setattr__(self, "_raw", raw)

    @property
    def raw(self) -> _GeneratedEdge:
        """The underlying generated SAND ``Edge`` model."""
        return cast(_GeneratedEdge, object.__getattribute__(self, "_raw"))

    @property
    def id(self) -> str | None:
        """The edge's object id within its relationship type."""
        return unset_to_none(self.raw.id)

    @property
    def type_name(self) -> str | None:
        """SAND relationship-type name (the generated model calls this ``type_``)."""
        return unset_to_none(self.raw.type_)

    @property
    def subtype(self) -> str | None:
        """The edge's relationship subtype, if any."""
        return unset_to_none(self.raw.subtype)

    @property
    def label(self) -> str | None:
        """Human-readable label for the edge, if SAND supplied one."""
        return unset_to_none(self.raw.label)

    @property
    def compound_values(self) -> list[str]:
        """The edge's compound (multi-part identity) values, if any."""
        value = unset_to_none(self.raw.compound_values)
        return list(value) if value is not None else []

    @property
    def endpoints(self) -> list[_GeneratedEndpoint]:
        """The vertices this edge connects, as generated ``Endpoint`` models."""
        value = unset_to_none(self.raw.endpoints)
        return list(value) if value is not None else []

    @property
    def fields(self) -> list[SummaryField]:
        """The summary fields SAND returned for the edge."""
        value = unset_to_none(self.raw.fields)
        return list(value) if value is not None else []

    @property
    def valid_from(self) -> datetime | None:
        """Bitemporal validity start of the edge, if versioned."""
        return unset_to_none(self.raw.valid_from)

    @property
    def valid_to(self) -> datetime | None:
        """Bitemporal validity end of the edge, if versioned."""
        return unset_to_none(self.raw.valid_to)

    @property
    def style(self) -> RelationshipStyle | None:
        """Rendering style SAND associated with the relationship, if any."""
        return unset_to_none(self.raw.style)

    def to_dict(self) -> JsonObject:
        """Return the edge as a plain-Python dict of its SAND fields."""
        return cast(JsonObject, raw_to_python(self.raw.to_dict()))

    def __eq__(self, other: object) -> bool:
        """Return whether two edges share the same type/id identity."""
        if not isinstance(other, Edge):
            return NotImplemented
        return self.id == other.id and self.type_name == other.type_name

    def __hash__(self) -> int:
        """Return a hash keyed on the edge's type and id."""
        return hash((self.type_name, self.id))

    def __repr__(self) -> str:
        """Return a debug representation with the edge's id and best label."""
        label = self.label or self.subtype or self.type_name or "edge"
        return f"Edge(id={self.id!r}, label={label!r})"


class CentralityMetrics:
    """Centrality scores of one vertex, returned by ``Search.centrality``.

    Wraps the generated SAND ``CentralityMetrics`` model. Every metric is
    ``float | None``; SAND omits a metric it did not compute.
    """

    __slots__ = ("_raw",)

    def __init__(self, raw: _GeneratedCentralityMetrics) -> None:
        """Wrap the generated SAND ``CentralityMetrics`` model."""
        object.__setattr__(self, "_raw", raw)

    @property
    def raw(self) -> _GeneratedCentralityMetrics:
        """The underlying generated SAND ``CentralityMetrics`` model."""
        return cast(_GeneratedCentralityMetrics, object.__getattribute__(self, "_raw"))

    @property
    def id(self) -> str | None:
        """The vertex id the metrics belong to (as given in the edges)."""
        return unset_to_none(self.raw.id)

    @property
    def degree(self) -> float | None:
        """Degree centrality: how many edges touch the vertex."""
        return unset_to_none(self.raw.degree)

    @property
    def eigen(self) -> float | None:
        """Eigenvector centrality: influence weighted by neighbours' influence."""
        return unset_to_none(self.raw.eigen)

    @property
    def close(self) -> float | None:
        """Closeness centrality: inverse mean distance to every other vertex."""
        return unset_to_none(self.raw.close)

    @property
    def between(self) -> float | None:
        """Betweenness centrality: share of shortest paths through the vertex."""
        return unset_to_none(self.raw.between)

    @property
    def influence1(self) -> float | None:
        """First-order influence centrality."""
        return unset_to_none(self.raw.influence1)

    @property
    def influence2(self) -> float | None:
        """Second-order influence centrality."""
        return unset_to_none(self.raw.influence2)

    def to_dict(self) -> JsonObject:
        """Return the metrics as ``{"id": ..., "degree": ..., ...}``."""
        return {
            "id": self.id,
            "degree": self.degree,
            "eigen": self.eigen,
            "close": self.close,
            "between": self.between,
            "influence1": self.influence1,
            "influence2": self.influence2,
        }

    def __eq__(self, other: object) -> bool:
        """Return whether two metric rows describe the same vertex with equal scores."""
        if not isinstance(other, CentralityMetrics):
            return NotImplemented
        return self.to_dict() == other.to_dict()

    def __hash__(self) -> int:
        """Return a hash keyed on the vertex id."""
        return hash(self.id)

    def __repr__(self) -> str:
        """Return a debug representation with the id and the degree score."""
        return f"CentralityMetrics(id={self.id!r}, degree={self.degree!r})"


class GraphResult:
    """Normalized graph result returned by ``Search.around_graph`` / ``expand_graph``.

    Provides typed access to ``vertices``, ``edges`` and ``counts``, with no
    ``Unset`` sentinels in user-facing field types. Drop down to
    :attr:`raw` for any field not surfaced as a typed property.
    """

    __slots__ = ("_raw", "_vertices", "_edges", "_counts")

    def __init__(self, raw: _GeneratedGraph) -> None:
        """Wrap the generated SAND ``Graph`` model with lazy typed accessors."""
        object.__setattr__(self, "_raw", raw)
        object.__setattr__(self, "_vertices", None)
        object.__setattr__(self, "_edges", None)
        object.__setattr__(self, "_counts", None)

    @property
    def raw(self) -> _GeneratedGraph:
        """The underlying generated SAND ``Graph`` model."""
        return cast(_GeneratedGraph, object.__getattribute__(self, "_raw"))

    @property
    def version(self) -> int | None:
        """SAND schema version of the graph payload, if reported."""
        return unset_to_none(self.raw.version)

    @property
    def vertices(self) -> list[Vertex]:
        """The graph's vertices as typed :class:`Vertex` wrappers (cached)."""
        cached = object.__getattribute__(self, "_vertices")
        if cached is not None:
            return cast(list[Vertex], cached)
        raw_value = unset_to_none(self.raw.vertices)
        wrapped: list[Vertex] = (
            [Vertex(item) for item in raw_value] if raw_value is not None else []
        )
        object.__setattr__(self, "_vertices", wrapped)
        return wrapped

    @property
    def edges(self) -> list[Edge]:
        """The graph's edges as typed :class:`Edge` wrappers (cached)."""
        cached = object.__getattribute__(self, "_edges")
        if cached is not None:
            return cast(list[Edge], cached)
        raw_value = unset_to_none(self.raw.edges)
        wrapped: list[Edge] = [Edge(item) for item in raw_value] if raw_value is not None else []
        object.__setattr__(self, "_edges", wrapped)
        return wrapped

    @property
    def counts(self) -> GraphCounts | None:
        """Vertex/edge totals for the graph, or ``None`` when not reported."""
        cached = object.__getattribute__(self, "_counts")
        if cached is not None:
            return cast(GraphCounts, cached)
        raw_counts = unset_to_none(self.raw.counts)
        if raw_counts is None:
            return None
        wrapped = GraphCounts(raw_counts)
        object.__setattr__(self, "_counts", wrapped)
        return wrapped

    @property
    def expansion_limit(self) -> int | None:
        """Per-node expansion cap SAND applied while building the graph."""
        return unset_to_none(self.raw.expansion_limit)

    @property
    def expansion_limit_exceeded(self) -> list[ObjectIdentifier]:
        """Objects whose expansion was truncated because the limit was hit."""
        value = unset_to_none(self.raw.expansion_limit_exceeded)
        return list(value) if value is not None else []

    @property
    def errors(self) -> list[Error2]:
        """Work SAND cancelled while it built the graph; empty when it finished everything.

        SAND still returns the vertices and edges when it cancels part of the work.
        On a large graph it skips the metrics calculation (error code 95232), so
        each vertex's ``degree`` and adjacent counts are missing.
        """
        value = unset_to_none(self.raw.errors)
        return list(value) if value is not None else []

    def to_dict(self) -> JsonObject:
        """Return the whole graph as a plain-Python dict of its SAND fields."""
        return cast(JsonObject, raw_to_python(self.raw.to_dict()))

    def __repr__(self) -> str:
        """Return a debug representation with the vertex and edge counts."""
        return f"GraphResult(vertices={len(self.vertices)}, edges={len(self.edges)})"


# ---------------------------------------------------------------------------
# Highlighting result wrapper (explain_match terminal)
# ---------------------------------------------------------------------------


class HighlightingResult:
    """Normalized highlighting result returned by ``Search.explain_match``."""

    __slots__ = ("_raw",)

    def __init__(self, raw: _GeneratedHighlighting) -> None:
        """Wrap the generated SAND ``Highlighting`` model."""
        object.__setattr__(self, "_raw", raw)

    @property
    def raw(self) -> _GeneratedHighlighting:
        """The underlying generated SAND ``Highlighting`` model."""
        return cast(_GeneratedHighlighting, object.__getattribute__(self, "_raw"))

    @property
    def version(self) -> int | None:
        """SAND schema version of the highlighting payload, if reported."""
        return unset_to_none(self.raw.version)

    @property
    def id(self) -> str | None:
        """The id of the document the match was explained for."""
        return unset_to_none(self.raw.id)

    @property
    def type_name(self) -> str | None:
        """SAND entity-type of the explained document (model's ``type_``)."""
        return unset_to_none(self.raw.type_)

    @property
    def query(self) -> SearchQueryModel | None:
        """The query whose match against the document was highlighted."""
        return unset_to_none(self.raw.query)

    @property
    def include_field_highlighting(self) -> bool | None:
        """Whether per-field highlighting fragments were requested."""
        return unset_to_none(self.raw.include_field_highlighting)

    @property
    def default_child_entity_limit(self) -> int | None:
        """Default cap on highlighted child-entity matches, if set."""
        return unset_to_none(self.raw.default_child_entity_limit)

    @property
    def field_highlighting(self) -> HighlightingFieldHighlighting | None:
        """Per-field highlighting fragments keyed by field, if present."""
        return unset_to_none(self.raw.field_highlighting)

    @property
    def child_entity_highlighting(self) -> HighlightingChildEntityHighlighting | None:
        """Highlighting fragments for matched child entities, if present."""
        return unset_to_none(self.raw.child_entity_highlighting)

    @property
    def masked_fields(self) -> HighlightingMaskedFields | None:
        """Fields hidden from the highlighting result by access control."""
        return unset_to_none(self.raw.masked_fields)

    @property
    def errors(self) -> list[Error2]:
        """Any per-field highlighting errors SAND reported."""
        value = unset_to_none(self.raw.errors)
        return list(value) if value is not None else []

    def to_dict(self) -> JsonObject:
        """Return the highlighting result as a plain-Python dict."""
        return cast(JsonObject, raw_to_python(self.raw.to_dict()))

    def __repr__(self) -> str:
        """Return a debug representation with the explained type and id."""
        return f"HighlightingResult(type={self.type_name!r}, id={self.id!r})"


# ---------------------------------------------------------------------------
# Multi-visualization response snapshot (execute terminal)
# ---------------------------------------------------------------------------


class SearchResponseSnapshot:
    """Readable wrapper over a raw SAND ``SearchResponse``.

    ``Search.execute(...)`` is the multi-visualization escape hatch. It
    accepts any combination of summary / table / count / facets requests
    and returns SAND's nested response shape. This wrapper trades the raw
    model's ugly repr (``<Unset object at 0x...>`` + nested
    ``additional_properties={...}``) for a clean ``{name: payload}``
    snapshot of the visualizations dict, while keeping the typed model
    accessible via :attr:`raw`.
    """

    __slots__ = ("_raw", "_visualizations")

    def __init__(self, raw: SearchResponse) -> None:
        """Wrap a raw SAND ``SearchResponse`` with lazy visualization access."""
        object.__setattr__(self, "_raw", raw)
        object.__setattr__(self, "_visualizations", None)

    @property
    def raw(self) -> SearchResponse:
        """The underlying generated SAND ``SearchResponse`` model."""
        return cast(SearchResponse, object.__getattribute__(self, "_raw"))

    @property
    def version(self) -> int | None:
        """SAND schema version of the response payload, if reported."""
        return unset_to_none(self.raw.version)

    @property
    def types(self) -> list[str]:
        """The entity types the search was scoped to."""
        value = unset_to_none(self.raw.types)
        return list(value) if value is not None else []

    @property
    def query(self) -> SearchQueryModel | None:
        """The query SAND echoed back for this response, if present."""
        return unset_to_none(self.raw.query)

    @property
    def visualizations(self) -> JsonObject:
        """Visualizations as ``{name: decoded-payload}``.

        Each entry is a plain-Python deep-copy of the visualization's
        ``to_dict()``, safe to ``json.dumps`` and printable without
        ``Unset`` noise. The original typed model is on :attr:`raw`.
        """
        cached = object.__getattribute__(self, "_visualizations")
        if cached is not None:
            return cast(JsonObject, cached)
        out: JsonObject = {}
        visualizations = unset_to_none(self.raw.visualizations)
        if visualizations is not None:
            for index, viz in enumerate(visualizations):
                payload = (
                    viz.to_dict() if hasattr(viz, "to_dict") else dict(cast(Mapping[str, Any], viz))
                )
                key = str(payload.get("type") or f"visualization_{index}")
                if key in out:
                    key = f"{key}_{index}"
                out[key] = raw_to_python(payload)
        object.__setattr__(self, "_visualizations", out)
        return out

    def to_dict(self) -> JsonObject:
        """Return the full response as a plain-Python dict of its SAND fields."""
        return cast(JsonObject, raw_to_python(self.raw.to_dict()))

    def __repr__(self) -> str:
        """Return a debug representation listing the visualization keys."""
        viz_keys = list(self.visualizations.keys())
        types_summary = self.types if self.types else None
        bits = []
        if types_summary is not None:
            bits.append(f"types={types_summary!r}")
        bits.append(f"visualizations={viz_keys!r}")
        return f"SearchResponseSnapshot({', '.join(bits)})"


__all__ = [
    "CentralityMetrics",
    "Edge",
    "GraphCounts",
    "GraphResult",
    "HighlightingResult",
    "PathEndpoint",
    "PathResult",
    "PathResults",
    "SearchHit",
    "SearchQueryModel",
    "SearchResponseSnapshot",
    "SearchResultRef",
    "SearchResults",
    "Vertex",
]
