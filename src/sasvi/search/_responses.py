# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Response normalization: turning SAND responses into result objects.

Owns the facets result (``Facets``, ``FacetBucket``), the lookup of one
visualization in a search response, hit counts, and the conversion of summary
hits, table rows and path collections into the result objects of
:mod:`sasvi.search.results`.
"""

from __future__ import annotations

import logging
from collections.abc import Iterator, Mapping
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, cast

from .._generated.sand.models.path_collection import PathCollection
from .._generated.sand.models.search_response import SearchResponse
from .._generated.sand.models.visualization_response_type_facets import (
    VisualizationResponseTypeFacets,
)
from .._generated.sand.models.visualization_response_type_hits import (
    VisualizationResponseTypeHits,
)
from .._generated.sand.models.visualization_response_type_summary import (
    VisualizationResponseTypeSummary,
)
from .._generated.sand.models.visualization_response_type_table import (
    VisualizationResponseTypeTable,
)
from .._generated.sand.types import UNSET, Unset
from .._protocols import AlertLookupProtocol, DocumentLookupProtocol
from .._typing import JsonObject
from ..errors import (
    InvalidSearchQueryError,
)
from ..handles import raw_get
from ._wire import SearchView
from .results import (
    PathEndpoint,
    PathResult,
    PathResults,
    SearchHit,
    SearchResults,
)

if TYPE_CHECKING:
    from ._search import Search


logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Facets result wrapper
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class FacetBucket:
    """One bucket inside a facet result, holding a value and its hit count."""

    label: str
    count: int
    raw: Mapping[str, Any]

    def to_dict(self) -> JsonObject:
        """Return a JSON-serializable snapshot of the bucket."""
        return {"label": self.label, "count": self.count}


@dataclass(frozen=True)
class Facets:
    """Lightweight wrapper over a SAND facets visualization response.

    Exposes the buckets through Pythonic helpers (``by_type``, ``by_field``,
    iteration) so callers don't need to walk the raw nested SAND model.

    The raw model is still available via :attr:`raw` for advanced cases.
    """

    raw: VisualizationResponseTypeFacets

    @property
    def mode(self) -> str | None:
        """The ``mode`` echoed back by SAND on the facets response."""
        value = getattr(self.raw, "mode", None)
        if isinstance(value, str):
            return value
        if value is None:
            return None
        return str(value)

    def fields(self) -> list[str]:
        """Return the field names that produced facet buckets."""
        return [name for name, _ in self._iter_field_buckets()]

    def by_field(self, name: str) -> list[FacetBucket]:
        """Return the buckets for one field, or an empty list if absent.

        Args:
            name: Field name as SAND reports it, one of :meth:`fields`. When
                several entity types facet the same field name, the first
                group's buckets are returned.

        Returns:
            The field's buckets, or ``[]`` when no facet has that name.
        """
        for field_name, buckets in self._iter_field_buckets():
            if field_name == name:
                return buckets
        return []

    def by_type(self) -> dict[str, int]:
        """Return a ``{entity_type_name: hit_count}`` mapping.

        Mirrors the per-type breakdown that SAND surfaces when the facets
        request returns type-level aggregations.
        """
        result: dict[str, int] = {}
        for bucket in self.by_field("_type") or self.by_field("type"):
            result[bucket.label] = bucket.count
        if result:
            return result

        # Fallback for older SAND payloads that surface the breakdown via the
        # hits-per-type structure rather than a facet bucket on ``_type``.
        hits_per_type = raw_get(self.raw, "hits_per_type", "hitsPerType", default=None)
        if isinstance(hits_per_type, list):
            for entry in cast(list[Any], hits_per_type):
                type_name = raw_get(entry, "type_", "type", default=None)
                count = raw_get(entry, "hit_count", "hitCount", "count", default=None)
                if isinstance(type_name, str) and isinstance(count, int):
                    result[type_name] = count
        return result

    def __iter__(self) -> Iterator[tuple[str, list[FacetBucket]]]:
        """Yield ``(field_name, buckets)`` pairs for every faceted field."""
        return iter(self._iter_field_buckets())

    def __len__(self) -> int:
        """Return the number of faceted fields present."""
        return sum(1 for _ in self._iter_field_buckets())

    def __repr__(self) -> str:
        """Return a summary of each faceted field and its bucket count."""
        field_summary = ", ".join(f"{name}({len(b)})" for name, b in self._iter_field_buckets())
        return f"Facets({field_summary})" if field_summary else "Facets(empty)"

    def to_dict(self) -> JsonObject:
        """Return a JSON-serializable snapshot of the facet buckets."""
        return {
            name: [bucket.to_dict() for bucket in buckets]
            for name, buckets in self._iter_field_buckets()
        }

    def _iter_field_buckets(self) -> list[tuple[str, list[FacetBucket]]]:
        out: list[tuple[str, list[FacetBucket]]] = []
        facets = getattr(self.raw, "facets", UNSET)
        if isinstance(facets, Unset):
            return out
        for facet in cast(list[Any], facets):
            # SAND groups facets by object type (``objectType`` plus a nested
            # ``facets`` list whose entries keep their fields in additional properties).
            # Reading only the top-level keys found no field name on any group, so every
            # live facets() call returned an empty result.
            group_entries = _facet_group_entries(facet)
            if group_entries is not None:
                out.extend(group_entries)
                continue
            field_name = raw_get(
                facet, "field_name", "fieldName", "field", default=None
            ) or raw_get(facet, "type_", "type", default=None)
            if not isinstance(field_name, str):
                continue
            buckets: list[FacetBucket] = []
            for bucket_obj in _facet_buckets_for(facet):
                buckets.append(bucket_obj)
            out.append((field_name, buckets))
        return out


def _facet_payload(entry: Any) -> Mapping[str, Any] | None:
    """Return one nested facet entry as a wire-form mapping, or ``None``."""
    if isinstance(entry, Mapping):
        return cast(Mapping[str, Any], entry)
    to_dict = getattr(entry, "to_dict", None)
    if callable(to_dict):
        payload = to_dict()
        if isinstance(payload, Mapping):
            return cast(Mapping[str, Any], payload)
    return None


def _facet_group_entries(group: Any) -> list[tuple[str, list[FacetBucket]]] | None:
    """Read one per-object-type facet group, or return ``None`` for another shape.

    A group carries ``objectType`` and a nested ``facets`` list. A ``type`` facet
    becomes the ``_type`` field with one bucket per entity type name; a ``terms``
    facet keeps its field name with one bucket per term; a ``range`` or
    ``dateRange`` facet yields one bucket per configured range.
    """
    object_type = raw_get(group, "object_type", "objectType", default=None)
    nested = raw_get(group, "facets", default=None)
    if not isinstance(object_type, str) or not isinstance(nested, list):
        return None
    out: list[tuple[str, list[FacetBucket]]] = []
    for entry in cast(list[Any], nested):
        payload = _facet_payload(entry)
        if payload is None:
            continue
        kind = payload.get("type")
        if kind == "type":
            name: object = "_type"
            items = payload.get("buckets")
            label_keys: tuple[str, ...] = ("type",)
        elif kind in ("range", "dateRange"):
            name = payload.get("field")
            items = payload.get("ranges")
            label_keys = ("description", "id")
        else:
            name = payload.get("field")
            items = payload.get("buckets")
            label_keys = ("term",)
        if not isinstance(name, str) or not isinstance(items, list):
            continue
        buckets: list[FacetBucket] = []
        for item in cast(list[Any], items):
            if not isinstance(item, Mapping):
                continue
            bucket = cast(Mapping[str, Any], item)
            label = next((bucket[k] for k in label_keys if bucket.get(k) is not None), None)
            if label is None:
                continue
            count = bucket.get("hitCount")
            buckets.append(
                FacetBucket(
                    label=str(label),
                    count=count if isinstance(count, int) else 0,
                    raw=dict(bucket),
                )
            )
        out.append((name, buckets))
    return out


def _facet_buckets_for(facet: Any) -> Iterator[FacetBucket]:
    """Yield FacetBucket entries for one nested facet payload."""
    # Newer SAND payload: facet has a `buckets` list directly.
    buckets = raw_get(facet, "buckets", default=None)
    if isinstance(buckets, list):
        for bucket in cast(list[Any], buckets):
            label = _facet_bucket_label(bucket)
            count = _facet_bucket_count(bucket)
            if label is None:
                continue
            yield FacetBucket(label=label, count=count, raw=_facet_bucket_raw(bucket))
        return

    # Older SAND payload: facet itself contains nested `facets` with bucket
    # entries (e.g. type-grouped facets).
    nested = raw_get(facet, "facets", default=None)
    if isinstance(nested, list):
        for entry in cast(list[Any], nested):
            extra = raw_get(entry, "additional_properties", default=None)
            extra_buckets = (
                extra.get("buckets") if isinstance(extra, Mapping) else None
            ) or raw_get(entry, "buckets", default=None)
            if isinstance(extra_buckets, list):
                for bucket in cast(list[Any], extra_buckets):
                    label = _facet_bucket_label(bucket)
                    count = _facet_bucket_count(bucket)
                    if label is None:
                        continue
                    yield FacetBucket(label=label, count=count, raw=_facet_bucket_raw(bucket))


def _facet_bucket_label(bucket: Any) -> str | None:
    for key in ("label", "type_label", "typeLabel", "value", "key", "type_", "type"):
        candidate = raw_get(bucket, key, default=None)
        if isinstance(candidate, str):
            return candidate
    if isinstance(bucket, Mapping):
        for key in ("label", "value", "key"):
            candidate = bucket.get(key)
            if isinstance(candidate, str):
                return candidate
    return None


def _facet_bucket_count(bucket: Any) -> int:
    for key in ("hit_count", "hitCount", "count", "doc_count", "docCount"):
        candidate = raw_get(bucket, key, default=None)
        if isinstance(candidate, int):
            return candidate
    if isinstance(bucket, Mapping):
        for key in ("hit_count", "hitCount", "count", "doc_count", "docCount"):
            candidate = bucket.get(key)
            if isinstance(candidate, int):
                return candidate
    return 0


def _facet_bucket_raw(bucket: Any) -> Mapping[str, Any]:
    if isinstance(bucket, Mapping):
        return dict(bucket)
    if hasattr(bucket, "to_dict"):
        try:
            payload = bucket.to_dict()
        except Exception as exc:  # noqa: BLE001 — the snapshot is best-effort, but never silent
            # A bucket whose generated to_dict() raised yielded a
            # FacetBucket with raw == {} and no log line.
            logger.warning(
                "Facet bucket of type %s could not be snapshotted (%s: %s); its raw payload "
                "is empty.",
                type(bucket).__name__,
                type(exc).__name__,
                exc,
            )
            payload = {}
        return cast(Mapping[str, Any], payload if isinstance(payload, Mapping) else {})
    return {}


def _expected_visualization_name(expected_type: type[Any]) -> str | None:
    names = {
        VisualizationResponseTypeSummary: "summary",
        VisualizationResponseTypeTable: "table",
        VisualizationResponseTypeHits: "hits",
        VisualizationResponseTypeFacets: "facets",
    }
    return names.get(expected_type)


def _extract_visualization(response: SearchResponse, expected_type: type[Any]) -> Any:
    visualizations = getattr(response, "visualizations", UNSET)
    if isinstance(visualizations, Unset):
        raise InvalidSearchQueryError("Search response did not include any visualizations")
    expected_name = _expected_visualization_name(expected_type)
    for visualization in cast(list[Any], visualizations):
        if isinstance(visualization, expected_type):
            return visualization
        raw = visualization.to_dict() if hasattr(visualization, "to_dict") else None
        if isinstance(raw, dict) and raw.get("type") == expected_name:
            return expected_type.from_dict(raw)
    raise InvalidSearchQueryError(
        f"Search response did not include the expected {expected_type.__name__} visualization"
    )


def _hit_count(response: SearchResponse) -> int:
    """Read the server's hit count out of a hits visualization.

    Args:
        response: The SAND response to a ``hits`` request.

    Returns:
        The server-reported total.

    Raises:
        InvalidSearchQueryError: When the response carries no hits visualization
            or the visualization carries no numeric hit count.
    """
    # ``count()`` answered 0 when the hits visualization carried no
    # ``hitCount``, which reads as "no matches" and is acted on as one; the
    # sync and async twins each held their own copy of the parse.
    payload = cast(
        VisualizationResponseTypeHits,
        _extract_visualization(response, VisualizationResponseTypeHits),
    )
    total = raw_get(payload, "hit_count", "hitCount", "total_hits", "totalHits")
    if isinstance(total, bool):
        total = None
    if isinstance(total, int):
        return total
    if isinstance(total, str) and total.isdigit():
        return int(total)
    raise InvalidSearchQueryError(
        "Search response carried a hits visualization without a numeric hitCount, "
        "so the number of matches is unknown."
    )


def _summary_fields(item: Any) -> dict[str, Any]:
    raw_fields = getattr(item, "fields", UNSET)
    if isinstance(raw_fields, Unset):
        return {}
    result: dict[str, Any] = {}
    for field in cast(list[Any], raw_fields):
        field_name = getattr(field, "field_name", UNSET)
        if isinstance(field_name, Unset):
            continue
        value = getattr(field, "value", UNSET)
        result[str(field_name)] = None if isinstance(value, Unset) else value
    return result


def _table_fields(row: Mapping[str, Any]) -> dict[str, Any]:
    return {
        str(key): value
        for key, value in row.items()
        if key not in {"id", "type", "label", "compoundValues"}
    }


def _normalize_path_collection(
    response: PathCollection,
    *,
    next_fetcher: Any | None = None,
    anext_fetcher: Any | None = None,
    requested_start: int | None = None,
    requested_limit: int | None = None,
) -> PathResults:
    raw_items = getattr(response, "items", UNSET)
    normalized_items: list[PathResult] = []
    if not isinstance(raw_items, Unset):
        for raw_path in cast(list[Any], raw_items):
            raw_endpoints = raw_get(raw_path, "endpoints", default=[])
            endpoints = [
                PathEndpoint(endpoint)
                for endpoint in cast(
                    list[Any], raw_endpoints if isinstance(raw_endpoints, list) else []
                )
            ]
            normalized_items.append(PathResult(endpoints=endpoints, raw=raw_path))

    count = getattr(response, "count", UNSET)
    start = getattr(response, "start", UNSET)
    limit = getattr(response, "limit", UNSET)
    # Every envelope field of a SAS collection is optional. This took
    # ``start`` and ``limit`` from the echo alone, so a response without
    # ``limit`` ended pagination after page one although ``count`` said more,
    # and one without ``start`` re-requested the page it had just read and
    # failed the walk as ``repeated_page``. The SDK knows what it asked for;
    # the echo is preferred when present and the request fills the gap.
    return PathResults(
        items=normalized_items,
        # Preserve None when the server omits the total so has_next can
        # fall back to the full-page heuristic instead of stopping after page 1.
        count=None if isinstance(count, Unset) else int(count),
        start=requested_start if isinstance(start, Unset) else int(start),
        limit=requested_limit if isinstance(limit, Unset) else int(limit),
        raw=response,
        next_fetcher=next_fetcher,
        anext_fetcher=anext_fetcher,
    )


def _normalize_summary_hits(
    *,
    visualization: VisualizationResponseTypeSummary,
    documents: DocumentLookupProtocol,
    alerts: AlertLookupProtocol,
) -> list[SearchHit]:
    results = getattr(visualization, "results", UNSET)
    if isinstance(results, Unset):
        return []
    normalized: list[SearchHit] = []
    for item in cast(list[Any], results):
        object_id = getattr(item, "id", UNSET)
        type_name = getattr(item, "type_", UNSET)
        if isinstance(object_id, Unset) or isinstance(type_name, Unset):
            continue
        label = getattr(item, "label", UNSET)
        normalized.append(
            SearchHit(
                entity_type_name=str(type_name),
                document_id=str(object_id),
                label=None if isinstance(label, Unset) else cast(str | None, label),
                fields=_summary_fields(item),
                raw=item,
                documents=documents,
                alerts=alerts,
            )
        )
    return normalized


def _normalize_table_hits(
    *,
    visualization: VisualizationResponseTypeTable,
    documents: DocumentLookupProtocol,
    alerts: AlertLookupProtocol,
) -> list[SearchHit]:
    rows = getattr(visualization, "data", UNSET)
    if isinstance(rows, Unset):
        return []
    normalized: list[SearchHit] = []
    for raw_row in cast(list[Any], rows):
        if not isinstance(raw_row, Mapping):
            continue
        object_id = raw_row.get("id")
        type_name = raw_row.get("type") or raw_row.get("_type")
        if object_id is None or type_name is None:
            continue
        label = raw_row.get("label")
        if not isinstance(label, str):
            label = raw_row.get("_label")
        normalized.append(
            SearchHit(
                entity_type_name=str(type_name),
                document_id=str(object_id),
                label=cast(str | None, label if isinstance(label, str) else None),
                fields=_table_fields(raw_row),
                raw=raw_row,
                documents=documents,
                alerts=alerts,
            )
        )
    return normalized


def _normalize_search_results(
    *,
    response: SearchResponse,
    view: SearchView,
    documents: DocumentLookupProtocol,
    alerts: AlertLookupProtocol,
    offset: int = 0,
    limit: int | None = None,
    source: Search | None = None,
) -> SearchResults:
    if view == "summary":
        summary_visualization = cast(
            VisualizationResponseTypeSummary,
            _extract_visualization(response, VisualizationResponseTypeSummary),
        )
        items = _normalize_summary_hits(
            visualization=summary_visualization,
            documents=documents,
            alerts=alerts,
        )
        hit_count = getattr(summary_visualization, "hit_count", UNSET)
    else:
        table_visualization = cast(
            VisualizationResponseTypeTable,
            _extract_visualization(response, VisualizationResponseTypeTable),
        )
        items = _normalize_table_hits(
            visualization=table_visualization,
            documents=documents,
            alerts=alerts,
        )
        hit_count = getattr(table_visualization, "hit_count", UNSET)

    # Keep "server said total" distinct from "fallback len(items)" so
    # pagination can trust hitCount instead of the page-size heuristic.
    server_total = None if isinstance(hit_count, Unset) else cast(int, hit_count)
    total = len(items) if server_total is None else server_total
    return SearchResults(
        items=items,
        total=total,
        server_total=server_total,
        raw=response,
        offset=offset,
        limit=limit if limit is not None else len(items),
        view=view,
        source=source,
    )


def _path_count(paths: PathResults) -> int:
    """Return a path collection's server-reported total, refusing an absent one.

    Args:
        paths: The first page of a path search.

    Returns:
        The server-reported path count.

    Raises:
        InvalidSearchQueryError: When the server omitted the count.
    """
    # An omitted count was reported as 0 paths.
    if paths.count is None:
        raise InvalidSearchQueryError(
            "Path search response carried no count, so the number of paths is unknown."
        )
    return paths.count
