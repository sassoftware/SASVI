# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Query and filter expressions: what a search matches.

Owns ``Q``, ``F``, ``field`` and ``FieldExpr``, the immutable expression
classes they return, the Lucene escaping and term serialization those
expressions apply, and the coercion of every accepted query or filter input
(an expression, a generated model, or a mapping) into an expression or a SAND
payload. Expressions are pure values: they compile to payloads and never send
anything.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping, Sequence
from copy import deepcopy
from dataclasses import dataclass
from datetime import date, datetime, time
from typing import Any, Literal, TypeAlias, cast

from .._generated.sand.models.object_identifier import ObjectIdentifier
from .._typing import JsonObject
from ..errors import (
    InvalidSearchInputError,
    InvalidSearchQueryError,
)
from ._wire import (
    FILTER_TYPES,
    QUERY_TYPES,
    DateAccuracy,
    GeneratedFilterModel,
    GeneratedQueryModel,
    GeoRelation,
    Language,
    SearchMode,
    _dataclass_snapshot,
    _deepcopy_to_dict,
    _normalize_identifier,
)


def _lucene_quoted_text(value: str) -> str:
    escaped = value.replace("\\", "\\\\").replace('"', '\\"')
    return f'"{escaped}"'


_LUCENE_SPECIAL_CHARS = frozenset('+-&|!(){}[]^"~*?:\\/')
_LUCENE_BOOLEAN_KEYWORDS = frozenset({"AND", "OR", "NOT"})
# The capture group keeps each whitespace run in the split output.
_WHITESPACE_SPLIT_RE = re.compile(r"(\s+)")
# A search field name: a letter or underscore, then letters, digits,
# underscores, dots (nested fields) and hyphens.
_SEARCH_FIELD_NAME_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_.\-]*$")


def _lucene_escape(text: str) -> str:
    r"""Rewrite ``text`` so the Lucene parser reads every part of it as a literal.

    Use this when interpolating untrusted input into a Lucene query. Escapes
    the full reserved set documented by Lucene: ``+ - && || ! ( ) { } [ ] ^ "
    ~ * ? : \ /``. A bare ``AND``, ``OR`` or ``NOT`` is sent as a quoted
    one-word phrase, which matches the word and carries no operator meaning.
    Whitespace stays as written, so the terms still combine under the parser's
    default operator.
    """
    # The keywords stayed active, so Search.text("x NOT y") excluded y
    # although its docstring promises a literal match. The parser only reads
    # the exact uppercase word between whitespace as an operator, so lowercase
    # words and longer words such as ORDER pass through.
    pieces: list[str] = []
    for piece in _WHITESPACE_SPLIT_RE.split(text):
        if piece in _LUCENE_BOOLEAN_KEYWORDS:
            pieces.append(f'"{piece}"')
            continue
        out: list[str] = []
        for char in piece:
            if char in _LUCENE_SPECIAL_CHARS:
                out.append("\\")
            out.append(char)
        pieces.append("".join(out))
    return "".join(pieces)


def _normalize_datetime(value: date | datetime) -> datetime:
    if isinstance(value, datetime):
        return value
    return datetime.combine(value, time.min)


def _serialize_term_value(value: Any) -> str:
    # ``None`` was sent as the literal string "None", a filter that
    # reads right and matches nothing.
    if value is None:
        raise InvalidSearchInputError(
            "A terms filter cannot match None; SAND has no null term. Drop the clause instead."
        )
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, date):
        return value.isoformat()
    return str(value)


def _term_values(values: Sequence[Any], *, method: str) -> tuple[str, ...]:
    """Serialize the values of a terms filter, refusing the shapes that mislead.

    Args:
        values: The caller's sequence of allowed values.
        method: The public method name, for the error message.

    Returns:
        The serialized terms.

    Raises:
        InvalidSearchInputError: When ``values`` is a bare string, is empty, or
            holds ``None``.
    """
    # A bare ``str`` is a ``Sequence``, so ``in_("abc")`` sent the terms
    # ``a``, ``b``, ``c``; an empty sequence sent ``terms: []``. Both read right
    # and match nothing.
    if isinstance(values, str | bytes):
        raise InvalidSearchInputError(
            f"{method} takes a sequence of values, not a single string; wrap it: [{values!r}]."
        )
    terms = tuple(_serialize_term_value(value) for value in values)
    if not terms:
        raise InvalidSearchInputError(f"{method} needs at least one value.")
    return terms


def _coerce_numeric_bound(value: float | date | datetime | None) -> float | None:
    if value is None:
        return None
    if isinstance(value, date | datetime):
        raise InvalidSearchInputError(
            "Numerical range filters do not accept date or datetime values; "
            "use F.date_range(...) instead."
        )
    return float(value)


def _bool_query(operator: str, queries: Sequence[QueryExpr]) -> QueryExpr:
    flattened: list[QueryExpr] = []
    for query in queries:
        if isinstance(query, QueryBooleanExpr) and query.operator == operator:
            flattened.extend(query.queries)
        else:
            flattened.append(query)
    return QueryBooleanExpr(operator=operator, queries=tuple(flattened))


def _bool_filter(operator: str, filters: Sequence[FilterExpr]) -> FilterExpr:
    flattened: list[FilterExpr] = []
    for filter_ in filters:
        if isinstance(filter_, FilterBooleanExpr) and filter_.operator == operator:
            flattened.extend(filter_.filters)
        else:
            flattened.append(filter_)
    return FilterBooleanExpr(operator=operator, filters=tuple(flattened))


class QueryExpr:
    """Base class for handwritten search query expressions."""

    def __and__(self, other: QueryExpr) -> QueryExpr:
        """Combine this and another query expression with a boolean ``and``."""
        return _bool_query("and", (self, other))

    def __or__(self, other: QueryExpr) -> QueryExpr:
        """Combine this and another query expression with a boolean ``or``."""
        return _bool_query("or", (self, other))

    def to_payload(self) -> JsonObject:
        """Render the expression to a SAND query payload."""
        raise NotImplementedError

    def to_dict(self) -> JsonObject:
        """Return the constructor-shaped query expression snapshot."""
        return _dataclass_snapshot(self)

    def raw_dict(self) -> JsonObject:
        """Return the SAND payload for this query expression."""
        return self.to_payload()


class FilterExpr:
    """Base class for handwritten search filter expressions."""

    def __and__(self, other: FilterExpr) -> FilterExpr:
        """Combine this and another filter expression with a boolean ``and``."""
        return _bool_filter("and", (self, other))

    def __or__(self, other: FilterExpr) -> FilterExpr:
        """Combine this and another filter expression with a boolean ``or``."""
        return _bool_filter("or", (self, other))

    def __invert__(self) -> FilterExpr:
        """Return the logical negation of this filter expression."""
        return FilterNotExpr(filter_=self)

    def to_payload(self) -> JsonObject:
        """Render the expression to a SAND filter payload."""
        raise NotImplementedError

    def to_dict(self) -> JsonObject:
        """Return the constructor-shaped filter expression snapshot."""
        return _dataclass_snapshot(self)

    def raw_dict(self) -> JsonObject:
        """Return the SAND payload for this filter expression."""
        return self.to_payload()


_SEARCH_MODES: frozenset[str] = frozenset({"standard", "synonym", "phonetic"})


def _normalize_search_modes(modes: Iterable[str] | None) -> tuple[SearchMode, ...]:
    """Validate text-query modes and put ``"standard"`` first.

    ``None`` means no modes. An explicitly empty collection, a bare string and
    an unknown value are rejected, because SAND answers each with HTTP 400.
    ``"standard"`` always leads the result: without it SAND searches only the
    fields that carry the synonym or phonetic feature, and a phonetic-only
    query also loses stemming and wildcards (observed live, 2026-10-20).
    """
    if modes is None:
        return ()
    if isinstance(modes, (str, bytes)):
        raise InvalidSearchInputError(
            f"modes must be a list of search modes, not a single string; got {modes!r}."
        )
    normalized: list[SearchMode] = ["standard"]
    given = False
    for mode in modes:
        given = True
        if not isinstance(mode, str) or mode not in _SEARCH_MODES:
            raise InvalidSearchInputError(
                f"Unknown search mode {mode!r}; expected one of {', '.join(sorted(_SEARCH_MODES))}."
            )
        if mode not in normalized:
            normalized.append(cast(SearchMode, mode))
    if not given:
        raise InvalidSearchInputError(
            "modes must name at least one search mode; pass None to send no modes."
        )
    return tuple(normalized)


@dataclass(frozen=True)
class TextQueryExpr(QueryExpr):
    """Free-text query expression.

    ``modes`` lists the SAND text-query modes (``"standard"``, ``"synonym"``,
    ``"phonetic"``). Any non-empty value is normalized to start with
    ``"standard"``, followed by the other modes without duplicates in their
    given order. It is sent only when non-empty, so a query without modes
    keeps SAND's default matching.
    """

    text: str
    language: str = "lucene"
    modes: tuple[SearchMode, ...] = ()

    def __post_init__(self) -> None:
        """Validate ``modes`` and put ``"standard"`` first.

        Raises:
            InvalidSearchInputError: When ``modes`` holds an unknown value, is
                a bare string, or is an empty non-tuple collection.
        """
        # The default ``()`` means "no modes"; any other value is validated.
        if self.modes != ():
            object.__setattr__(self, "modes", _normalize_search_modes(self.modes))

    def to_payload(self) -> JsonObject:
        """Render the free-text query as a SAND payload."""
        payload: JsonObject = {"type": "text", "language": self.language, "text": self.text}
        if self.modes:
            payload["modes"] = list(self.modes)
        return payload

    def to_dict(self) -> JsonObject:
        """Return the constructor-shaped snapshot, omitting ``modes`` when empty."""
        return _dataclass_snapshot(self, exclude=frozenset() if self.modes else {"modes"})


@dataclass(frozen=True)
class IdsQueryExpr(QueryExpr):
    """Object-id query expression."""

    object_ids: tuple[ObjectIdentifier, ...]

    def to_payload(self) -> JsonObject:
        """Render the object-id query as a SAND payload."""
        return {
            "type": "object",
            "objectIds": [identifier.to_dict() for identifier in self.object_ids],
        }


@dataclass(frozen=True)
class CompoundQueryExpr(QueryExpr):
    """Compound-value query expression."""

    compound_values: tuple[str, ...]

    def to_payload(self) -> JsonObject:
        """Render the compound-value query as a SAND payload."""
        return {
            "type": "compound",
            "compoundValues": list(self.compound_values),
        }


@dataclass(frozen=True)
class QueryBooleanExpr(QueryExpr):
    """Boolean query expression composed of nested query clauses."""

    operator: str
    queries: tuple[QueryExpr, ...]

    def to_payload(self) -> JsonObject:
        """Render the boolean query as a SAND payload."""
        return {
            "type": self.operator,
            "queries": [query.to_payload() for query in self.queries],
        }


@dataclass(frozen=True)
class RawQueryExpr(QueryExpr):
    """Wrapper for an already-formed raw/generated query payload."""

    payload: Mapping[str, Any]

    def to_payload(self) -> JsonObject:
        """Return a deep-copied raw query payload."""
        return deepcopy(dict(self.payload))


@dataclass(frozen=True)
class TermsFilterExpr(FilterExpr):
    """Exact-match filter over one or more serialized term values."""

    field: str
    terms: tuple[str, ...]
    object_type: str | None = None

    def to_payload(self) -> JsonObject:
        """Render the terms filter as a SAND payload."""
        payload: dict[str, Any] = {
            "type": "terms",
            "field": self.field,
            "terms": list(self.terms),
        }
        if self.object_type is not None:
            payload["objectType"] = self.object_type
        return payload


@dataclass(frozen=True)
class RangeFilterExpr(FilterExpr):
    """Numeric range filter expression."""

    field: str
    gt: float | None = None
    gte: float | None = None
    lt: float | None = None
    lte: float | None = None

    def to_payload(self) -> JsonObject:
        """Render the numeric range filter as a SAND payload."""
        payload: dict[str, Any] = {"type": "range", "field": self.field}
        if self.gt is not None:
            payload["gt"] = self.gt
        if self.gte is not None:
            payload["gte"] = self.gte
        if self.lt is not None:
            payload["lt"] = self.lt
        if self.lte is not None:
            payload["lte"] = self.lte
        return payload


@dataclass(frozen=True)
class DateRangeFilterExpr(FilterExpr):
    """Date/datetime range filter expression."""

    field: str
    gt: datetime | None = None
    gte: datetime | None = None
    lt: datetime | None = None
    lte: datetime | None = None
    accuracy: str | None = None

    def to_payload(self) -> JsonObject:
        """Render the date range filter as a SAND payload."""
        payload: dict[str, Any] = {"type": "dateRange", "field": self.field}
        if self.accuracy is not None:
            payload["accuracy"] = self.accuracy
        if self.gt is not None:
            payload["gt"] = self.gt.isoformat()
        if self.gte is not None:
            payload["gte"] = self.gte.isoformat()
        if self.lt is not None:
            payload["lt"] = self.lt.isoformat()
        if self.lte is not None:
            payload["lte"] = self.lte.isoformat()
        return payload


@dataclass(frozen=True)
class TypeFilterExpr(FilterExpr):
    """Entity-type filter expression."""

    types: tuple[str, ...]

    def to_payload(self) -> JsonObject:
        """Render the type filter as a SAND payload."""
        # A type name interpolated into Lucene text could widen the
        # server-side scope. Type names travel only as JSON list
        # members. The compiler that built ``_type:`` text had no caller and
        # is gone, so keep it that way: never format a type name into a query.
        return {"type": "type", "types": list(self.types)}


@dataclass(frozen=True)
class QueryFilterExpr(FilterExpr):
    """Filter expression that embeds a nested query."""

    query: QueryExpr

    def to_payload(self) -> JsonObject:
        """Render the query-backed filter as a SAND payload."""
        return {"type": "query", "query": self.query.to_payload()}


@dataclass(frozen=True)
class GeoBoxFilterExpr(FilterExpr):
    """Geographic bounding-box filter expression."""

    coordinates: tuple[tuple[float, float], tuple[float, float]]

    def to_payload(self) -> JsonObject:
        """Render the box filter as a SAND payload."""
        return {
            "type": "box",
            "coordinates": [list(item) for item in self.coordinates],
        }


@dataclass(frozen=True)
class GeoPolygonFilterExpr(FilterExpr):
    """Geographic polygon filter expression."""

    coordinates: tuple[tuple[float, float], ...]

    def to_payload(self) -> JsonObject:
        """Render the polygon filter as a SAND payload."""
        return {
            "type": "polygon",
            "coordinates": [list(item) for item in self.coordinates],
        }


@dataclass(frozen=True)
class GeoRadiusFilterExpr(FilterExpr):
    """Geographic radius filter expression."""

    coordinates: tuple[float, float]
    radius: str

    def to_payload(self) -> JsonObject:
        """Render the radius filter as a SAND payload."""
        return {
            "type": "radius",
            "coordinates": list(self.coordinates),
            "radius": self.radius,
        }


@dataclass(frozen=True)
class GeoShapeFilterExpr(FilterExpr):
    """Geographic shape filter expression."""

    relation: str | None = None
    shape: Mapping[str, Any] | None = None
    id: str | None = None

    def to_payload(self) -> JsonObject:
        """Render the shape filter as a SAND payload."""
        payload: dict[str, Any] = {"type": "shape"}
        if self.relation is not None:
            payload["relation"] = self.relation
        if self.shape is not None:
            payload["shape"] = dict(self.shape)
        if self.id is not None:
            payload["id"] = self.id
        return payload


def _resolve_stored_shape_id(stored: Any, *, fallback: str | None) -> str | None:
    """Extract the ``.id`` from a stored-shape record, falling back to ``fallback``.

    Accepts the curated ``sasvi.admin.Shape`` as well as anything that exposes a
    string ``.id`` attribute (generated ``GeoJsonShape`` payloads, plain
    dicts).
    """
    if stored is None:
        return fallback
    if isinstance(stored, str):
        return stored
    if isinstance(stored, Mapping):
        value = stored.get("id")
        if isinstance(value, str):
            return value
        return fallback
    candidate = getattr(stored, "id", None)
    if isinstance(candidate, str):
        return candidate
    return fallback


@dataclass(frozen=True)
class FilterBooleanExpr(FilterExpr):
    """Boolean filter expression composed of nested filter clauses."""

    operator: str
    filters: tuple[FilterExpr, ...]

    def to_payload(self) -> JsonObject:
        """Render the boolean filter as a SAND payload."""
        return {
            "type": self.operator,
            "filters": [filter_.to_payload() for filter_ in self.filters],
        }


@dataclass(frozen=True)
class FilterNotExpr(FilterExpr):
    """Negated filter expression."""

    filter_: FilterExpr

    def to_payload(self) -> JsonObject:
        """Render the negated filter as a SAND payload."""
        return {"type": "not", "filter": self.filter_.to_payload()}


@dataclass(frozen=True)
class RawFilterExpr(FilterExpr):
    """Wrapper for an already-formed raw/generated filter payload."""

    payload: Mapping[str, Any]

    def to_payload(self) -> JsonObject:
        """Return a deep-copied raw filter payload."""
        return deepcopy(dict(self.payload))


@dataclass(frozen=True, eq=False)
class FieldExpr:
    """Convenience field-centric filter builder used by ``F`` and comparisons."""

    name: str
    object_type: str | None = None

    def to_dict(self) -> JsonObject:
        """Return the constructor-shaped field-expression snapshot."""
        return _dataclass_snapshot(self)

    def __eq__(self, other: object) -> FilterExpr:  # type: ignore[override]
        """Build an exact-match filter comparing this field to ``other``."""
        return self._exact_filter(cast(Any, other))

    def __ne__(self, other: object) -> FilterExpr:  # type: ignore[override]
        """Build a negated exact-match filter for this field against ``other``."""
        return ~self._exact_filter(cast(Any, other))

    def __gt__(self, other: float | date | datetime) -> FilterExpr:
        """Build a strictly-greater-than range filter for this field."""
        return self._range_filter(gt=other)

    def __ge__(self, other: float | date | datetime) -> FilterExpr:
        """Build a greater-than-or-equal range filter for this field."""
        return self._range_filter(gte=other)

    def __lt__(self, other: float | date | datetime) -> FilterExpr:
        """Build a strictly-less-than range filter for this field."""
        return self._range_filter(lt=other)

    def __le__(self, other: float | date | datetime) -> FilterExpr:
        """Build a less-than-or-equal range filter for this field."""
        return self._range_filter(lte=other)

    def in_(self, values: Sequence[Any]) -> FilterExpr:
        """Build a terms filter matching any of the supplied values.

        Args:
            values: Allowed field values; a list or tuple, never a bare string.

        Returns:
            A terms filter expression.

        Raises:
            InvalidSearchInputError: When ``values`` is a bare string, is
                empty, or holds ``None``.
        """
        return TermsFilterExpr(
            field=self.name,
            terms=_term_values(values, method="in_()"),
            object_type=self.object_type,
        )

    def between(self, lower: float | date | datetime, upper: float | date | datetime) -> FilterExpr:
        """Build an inclusive range filter.

        Args:
            lower: Inclusive lower bound.
            upper: Inclusive upper bound.

        Returns:
            A numeric or date-range filter expression.
        """
        return self._range_filter(gte=lower, lte=upper)

    def date_between(
        self,
        lower: date | datetime,
        upper: date | datetime,
        *,
        accuracy: str | None = None,
    ) -> FilterExpr:
        """Build an inclusive date/datetime range filter.

        Args:
            lower: Inclusive lower bound.
            upper: Inclusive upper bound.
            accuracy: Optional SAND accuracy hint.

        Returns:
            A date-range filter expression.
        """
        return DateRangeFilterExpr(
            field=self.name,
            gte=_normalize_datetime(lower),
            lte=_normalize_datetime(upper),
            accuracy=accuracy,
        )

    def contains_query(self, value: str | TextQueryExpr, *, language: str = "lucene") -> FilterExpr:
        """Build a field-scoped text query filter.

        A prebuilt ``TextQueryExpr`` keeps its ``language`` and ``modes``.

        Args:
            value: Search text or a prebuilt raw ``TextQueryExpr``.
            language: Query parser/language identifier accepted by SAND.

        Returns:
            A query-backed filter expression scoped to this field.

        Raises:
            InvalidSearchQueryError: If the field name is anything other than a
                letter or underscore followed by letters, digits, underscores,
                dots and hyphens.
        """
        # The field name goes into the query string, so a name such as
        # ``name:* OR secret`` rewrote the filter into a wider query.
        if not _SEARCH_FIELD_NAME_RE.match(self.name):
            raise InvalidSearchQueryError(
                f"Invalid field name {self.name!r} for contains_query: a field name starts "
                "with a letter or underscore and holds only letters, digits, underscores, "
                "dots and hyphens."
            )
        modes: tuple[SearchMode, ...] = ()
        if isinstance(value, TextQueryExpr):
            language = value.language
            modes = value.modes
            value = value.text
            lucene_text = f"{self.name}:({value})"
        else:
            lucene_text = f"{self.name}:({_lucene_quoted_text(value)})"
        return QueryFilterExpr(
            query=TextQueryExpr(text=lucene_text, language=language, modes=modes)
        )

    def _exact_filter(self, value: Any) -> FilterExpr:
        if isinstance(value, datetime):
            return DateRangeFilterExpr(
                field=self.name,
                gte=value,
                lte=value,
                accuracy="second",
            )
        if isinstance(value, date):
            normalized = _normalize_datetime(value)
            return DateRangeFilterExpr(
                field=self.name,
                gte=normalized,
                lte=normalized,
                accuracy="day",
            )
        if isinstance(value, bool):
            return TermsFilterExpr(
                field=self.name,
                terms=(_serialize_term_value(value),),
                object_type=self.object_type,
            )
        if isinstance(value, int | float):
            numeric = float(value)
            return RangeFilterExpr(field=self.name, gte=numeric, lte=numeric)
        return TermsFilterExpr(
            field=self.name,
            terms=(_serialize_term_value(value),),
            object_type=self.object_type,
        )

    def _range_filter(
        self,
        *,
        gt: float | date | datetime | None = None,
        gte: float | date | datetime | None = None,
        lt: float | date | datetime | None = None,
        lte: float | date | datetime | None = None,
    ) -> FilterExpr:
        values = tuple(value for value in (gt, gte, lt, lte) if value is not None)
        if values and all(isinstance(value, date | datetime) for value in values):
            return DateRangeFilterExpr(
                field=self.name,
                gt=_normalize_datetime(cast(date | datetime, gt)) if gt is not None else None,
                gte=_normalize_datetime(cast(date | datetime, gte)) if gte is not None else None,
                lt=_normalize_datetime(cast(date | datetime, lt)) if lt is not None else None,
                lte=_normalize_datetime(cast(date | datetime, lte)) if lte is not None else None,
            )
        return RangeFilterExpr(
            field=self.name,
            gt=_coerce_numeric_bound(gt),
            gte=_coerce_numeric_bound(gte),
            lt=_coerce_numeric_bound(lt),
            lte=_coerce_numeric_bound(lte),
        )


class GeoNamespace:
    """Namespace for geographic filter helpers."""

    def box(
        self,
        top_left: tuple[float, float],
        bottom_right: tuple[float, float],
    ) -> FilterExpr:
        """Build a geographic bounding-box filter.

        Args:
            top_left: Longitude/latitude pair for the top-left corner.
            bottom_right: Longitude/latitude pair for the bottom-right corner.

        Returns:
            A geographic box filter expression.
        """
        return GeoBoxFilterExpr(
            coordinates=(
                (float(top_left[0]), float(top_left[1])),
                (float(bottom_right[0]), float(bottom_right[1])),
            )
        )

    def radius(self, center: tuple[float, float], radius: str) -> FilterExpr:
        """Build a geographic radius filter.

        Args:
            center: Longitude/latitude pair for the circle center.
            radius: Radius string such as ``"5km"`` or ``"500m"``.

        Returns:
            A geographic radius filter expression.
        """
        return GeoRadiusFilterExpr(
            coordinates=(float(center[0]), float(center[1])),
            radius=radius,
        )

    def polygon(self, *coordinates: tuple[float, float]) -> FilterExpr:
        """Build a geographic polygon filter.

        Args:
            *coordinates: Polygon points as longitude/latitude pairs.

        Returns:
            A geographic polygon filter expression.
        """
        normalized = tuple((float(item[0]), float(item[1])) for item in coordinates)
        return GeoPolygonFilterExpr(coordinates=normalized)

    def shape(
        self,
        *,
        relation: GeoRelation | None = None,
        shape: Mapping[str, Any] | None = None,
        id: str | None = None,
        stored: Any = None,
    ) -> FilterExpr:
        """Build a geographic shape filter from inline GeoJSON or a stored id.

        Args:
            relation: Optional spatial relation. Supported values are
                ``"contains"``, ``"disjoint"``, ``"intersects"``, and
                ``"within"``.
            shape: Optional inline GeoJSON-like mapping. Coordinate arrays
                should use ``(longitude, latitude)`` order.
            id: Optional identifier of a preconfigured stored shape. Use this
                instead of ``shape`` when the geometry already exists in SAND
                configuration.
            stored: Optional stored-shape record (e.g. the ``Shape`` returned
                by ``client.admin.shapes``). Its ``.id`` is used as the
                stored-shape reference.

        Returns:
            A geographic shape filter expression.
        """
        resolved_id = _resolve_stored_shape_id(stored, fallback=id)
        return GeoShapeFilterExpr(relation=relation, shape=shape, id=resolved_id)


class Q:
    """Namespace of query builder helpers for SAND searches."""

    @staticmethod
    def text(
        text: str,
        *,
        language: Language = "lucene",
        modes: Iterable[SearchMode] | None = None,
    ) -> QueryExpr:
        """Build a free-text query expression.

        ``text`` is passed to SAND verbatim. When ``language="lucene"`` (the
        default), SAND interprets any Lucene metacharacters in ``text`` as
        query syntax. Use :meth:`Q.safe_text` instead whenever the value
        comes from untrusted input.

        Args:
            text: Search text in the syntax expected by ``language``.
            language: Query parser/language identifier accepted by SAND. The
                common default is ``"lucene"``.
            modes: SAND text-query modes, for example ``["synonym"]`` to
                expand the tenant's synonym list or ``["phonetic"]`` to match
                sound-alike terms. ``"standard"`` is always sent first,
                because without it SAND searches only the fields that carry
                the synonym or phonetic feature; the other modes follow
                without duplicates in your order. ``None`` (the default)
                sends no modes. For a synonym-only or phonetic-only query,
                send a raw query mapping instead.

        Returns:
            A query expression that can be passed to ``Search.query()`` or
            combined with other query expressions.

        Raises:
            InvalidSearchInputError: When ``modes`` is empty, a bare string,
                or holds a value other than ``"standard"``, ``"synonym"`` or
                ``"phonetic"``.
        """
        return TextQueryExpr(text=text, language=language, modes=_normalize_search_modes(modes))

    @staticmethod
    def safe_text(
        text: str,
        *,
        language: Literal["lucene"] = "lucene",
        modes: Iterable[SearchMode] | None = None,
    ) -> QueryExpr:
        r"""Build a free-text Lucene query with metacharacters escaped.

        Use this instead of :meth:`Q.text` whenever ``text`` originates from
        untrusted input (UI fields, URLs, third-party payloads). Every
        reserved Lucene character (``+ - && || ! ( ) { } [ ] ^ " ~ * ? : \
        /``) is escaped, and a bare ``AND``, ``OR`` or ``NOT`` is sent as a
        quoted word, so the value parses as literal terms and cannot broaden
        or narrow the query's scope.

        Args:
            text: Search text. Treated as a literal.
            language: Must be ``"lucene"``. Other parsers do not share
                Lucene's escape rules and would silently misinterpret the
                output.
            modes: SAND text-query modes such as ``["synonym"]`` or
                ``["phonetic"]``. ``"standard"`` is always sent first.
                ``None`` (the default) sends no modes. See :meth:`Q.text`.

        Returns:
            A query expression equivalent to a literal-match against
            ``text``.

        Raises:
            InvalidSearchInputError: If ``language`` is not ``"lucene"``, or
                ``modes`` is empty, a bare string, or holds an unknown mode.
        """
        if language != "lucene":
            raise InvalidSearchInputError(
                "Q.safe_text only supports language='lucene'; "
                "use Q.text with explicit escaping for other parsers."
            )
        return TextQueryExpr(
            text=_lucene_escape(text), language=language, modes=_normalize_search_modes(modes)
        )

    @staticmethod
    def ids(*object_ids: ObjectIdentifier | tuple[str, str] | Any) -> QueryExpr:
        """Build an object-id query from identifiers or bound objects.

        Args:
            *object_ids: ``ObjectIdentifier`` instances, ``(type, id)`` tuples,
                or bound objects exposing ``type``/``id``-like attributes.

        Returns:
            A query expression that targets the supplied objects directly.
        """
        return IdsQueryExpr(object_ids=tuple(_normalize_identifier(item) for item in object_ids))

    @staticmethod
    def compound(*values: str) -> QueryExpr:
        """Build a compound-value query expression.

        Args:
            *values: Compound values as returned by SAND result payloads.

        Returns:
            A query expression that targets the supplied compound values.
        """
        return CompoundQueryExpr(compound_values=tuple(values))


class F:
    """Namespace of filter builder helpers for SAND searches."""

    @staticmethod
    def term(field: str, value: Any, *, object_type: str | None = None) -> FilterExpr:
        """Build an exact-match filter for one field.

        Args:
            field: Field name to filter on.
            value: Exact value to match. Dates, datetimes, booleans, and numerics
                are normalized into the corresponding SAND filter shape.
            object_type: Optional object/entity type name when the field name is
                ambiguous across types.

        Returns:
            A filter expression for use with ``Search.filter()``.

        Raises:
            InvalidSearchInputError: When ``value`` is ``None``; SAND has no
                null term.
        """
        return FieldExpr(name=field, object_type=object_type)._exact_filter(value)

    @staticmethod
    def terms(
        field: str,
        values: Sequence[Any],
        *,
        object_type: str | None = None,
    ) -> FilterExpr:
        """Build a multi-value terms filter for one field.

        Args:
            field: Field name to filter on.
            values: Allowed values for the field.
            object_type: Optional object/entity type name when the field name is
                ambiguous across types.

        Returns:
            A filter expression that matches any supplied value.

        Raises:
            InvalidSearchInputError: When ``values`` is a bare string, is
                empty, or holds ``None``.
        """
        return TermsFilterExpr(
            field=field,
            terms=_term_values(values, method="F.terms()"),
            object_type=object_type,
        )

    @staticmethod
    def range(
        field: str,
        *,
        gt: float | None = None,
        gte: float | None = None,
        lt: float | None = None,
        lte: float | None = None,
    ) -> FilterExpr:
        """Build a numeric range filter for one field.

        Args:
            field: Field name to filter on.
            gt: Strict lower bound.
            gte: Inclusive lower bound.
            lt: Strict upper bound.
            lte: Inclusive upper bound.

        Returns:
            A numeric range filter expression.
        """
        return RangeFilterExpr(
            field=field,
            gt=gt,
            gte=gte,
            lt=lt,
            lte=lte,
        )

    @staticmethod
    def date_range(
        field: str,
        *,
        gt: date | datetime | None = None,
        gte: date | datetime | None = None,
        lt: date | datetime | None = None,
        lte: date | datetime | None = None,
        accuracy: DateAccuracy | None = None,
    ) -> FilterExpr:
        """Build a date/datetime range filter for one field.

        Args:
            field: Field name to filter on.
            gt: Strict lower datetime/date bound.
            gte: Inclusive lower datetime/date bound.
            lt: Strict upper datetime/date bound.
            lte: Inclusive upper datetime/date bound.
            accuracy: Optional SAND accuracy hint such as ``"day"`` or
                ``"second"``.

        Returns:
            A date range filter expression.
        """
        return DateRangeFilterExpr(
            field=field,
            gt=_normalize_datetime(gt) if gt is not None else None,
            gte=_normalize_datetime(gte) if gte is not None else None,
            lt=_normalize_datetime(lt) if lt is not None else None,
            lte=_normalize_datetime(lte) if lte is not None else None,
            accuracy=accuracy,
        )

    @staticmethod
    def type(*types: str) -> FilterExpr:
        """Build a filter that restricts results to one or more entity types.

        Args:
            *types: Entity type names accepted by SAND.

        Returns:
            A type filter expression.
        """
        return TypeFilterExpr(types=tuple(types))

    @staticmethod
    def query(query: QueryInput) -> FilterExpr:
        """Wrap a query expression so it can be used as a filter clause.

        Args:
            query: Handwritten query expression, generated query model, or raw
                mapping payload.

        Returns:
            A filter expression containing the supplied query.
        """
        return QueryFilterExpr(query=_coerce_query_expr(query))

    @staticmethod
    def geo_box(
        *,
        top_left: tuple[float, float],
        bottom_right: tuple[float, float],
    ) -> FilterExpr:
        """Build a geographic bounding-box filter.

        Args:
            top_left: Longitude/latitude pair for the top-left corner.
            bottom_right: Longitude/latitude pair for the bottom-right corner.

        Returns:
            A geographic box filter expression.
        """
        return GeoNamespace().box(top_left=top_left, bottom_right=bottom_right)

    @staticmethod
    def geo_radius(*, center: tuple[float, float], radius: str) -> FilterExpr:
        """Build a geographic radius filter.

        Args:
            center: Longitude/latitude pair for the circle center.
            radius: Radius string such as ``"5km"`` or ``"500m"``.

        Returns:
            A geographic radius filter expression.
        """
        return GeoNamespace().radius(center=center, radius=radius)

    @staticmethod
    def geo_polygon(*coordinates: tuple[float, float]) -> FilterExpr:
        """Build a geographic polygon filter.

        Args:
            *coordinates: Polygon points as longitude/latitude pairs.

        Returns:
            A geographic polygon filter expression.
        """
        return GeoNamespace().polygon(*coordinates)

    @staticmethod
    def geo_shape(
        *,
        relation: GeoRelation | None = None,
        shape: Mapping[str, Any] | None = None,
        id: str | None = None,
        stored: Any = None,
    ) -> FilterExpr:
        """Build a geographic shape filter from inline GeoJSON or a stored shape id.

        Args:
            relation: Optional spatial relation. Supported values are
                ``"contains"``, ``"disjoint"``, ``"intersects"``, and
                ``"within"``.
            shape: Optional inline GeoJSON-like mapping. Coordinate arrays
                should use ``(longitude, latitude)`` order.
            id: Optional identifier of a preconfigured stored shape. Use this
                instead of ``shape`` when the geometry already exists in SAND
                configuration.
            stored: Optional stored-shape record (e.g. the ``Shape`` returned
                by ``client.admin.shapes``). Its ``.id`` is used as the
                stored-shape reference.

        Returns:
            A geographic shape filter expression.
        """
        return GeoNamespace().shape(relation=relation, shape=shape, id=id, stored=stored)


def field(name: str, *, object_type: str | None = None) -> FieldExpr:
    """Return a :class:`FieldExpr` for the named field.

    ``field("score") > 7`` is the canonical, Pythonic way to compose filters
    via operator overloads. Equivalent to ``FieldExpr(name=name)`` plus the
    optional ``object_type`` qualifier when the field name is ambiguous
    across entity types.

    Args:
        name: Field name to build a field expression for.
        object_type: Optional entity-type qualifier when the field name
            collides across multiple entity types in the search scope.

    Returns:
        A :class:`FieldExpr` supporting ``==``, ``!=``, ``<``, ``<=``,
        ``>``, ``>=``, :meth:`FieldExpr.in_`, :meth:`FieldExpr.between`,
        :meth:`FieldExpr.date_between`, and :meth:`FieldExpr.contains_query`.
    """
    return FieldExpr(name=name, object_type=object_type)


QueryInput: TypeAlias = QueryExpr | GeneratedQueryModel | Mapping[str, Any]
FilterInput: TypeAlias = FilterExpr | GeneratedFilterModel | Mapping[str, Any]


def _coerce_query_payload(value: QueryInput | None) -> dict[str, Any] | None:
    if value is None:
        return None
    if isinstance(value, QueryExpr):
        return value.to_payload()
    if isinstance(value, QUERY_TYPES):
        return _deepcopy_to_dict(value)
    if isinstance(value, Mapping):
        return deepcopy(dict(value))
    raise InvalidSearchInputError(
        "Expected a search query expression, generated query model, or mapping"
    )


def _coerce_filter_payload(value: FilterInput | None) -> dict[str, Any] | None:
    if value is None:
        return None
    if isinstance(value, FilterExpr):
        return value.to_payload()
    if isinstance(value, FILTER_TYPES):
        return _deepcopy_to_dict(value)
    if isinstance(value, Mapping):
        return deepcopy(dict(value))
    raise InvalidSearchInputError(
        "Expected a search filter expression, generated filter model, or mapping"
    )


def _coerce_query_expr(value: QueryInput) -> QueryExpr:
    if isinstance(value, QueryExpr):
        return value
    if isinstance(value, QUERY_TYPES):
        return RawQueryExpr(payload=_deepcopy_to_dict(value))
    if isinstance(value, Mapping):
        return RawQueryExpr(payload=deepcopy(dict(value)))
    raise InvalidSearchInputError(
        "Expected a search query expression, generated query model, or mapping"
    )


def _coerce_filter_expr(value: FilterInput) -> FilterExpr:
    if isinstance(value, FilterExpr):
        return value
    if isinstance(value, FILTER_TYPES):
        return RawFilterExpr(payload=_deepcopy_to_dict(value))
    if isinstance(value, Mapping):
        return RawFilterExpr(payload=deepcopy(dict(value)))
    raise InvalidSearchInputError(
        "Expected a search filter expression, generated filter model, or mapping"
    )


def _combine_query(existing: QueryExpr | None, value: QueryInput) -> QueryExpr:
    query = _coerce_query_expr(value)
    if existing is None:
        return query
    return existing & query


def _combine_filter(existing: FilterExpr | None, value: FilterInput) -> FilterExpr:
    filter_ = _coerce_filter_expr(value)
    if existing is None:
        return filter_
    return existing & filter_
