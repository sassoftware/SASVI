# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""The SAND wire vocabulary every search module shares.

Owns the unions of generated query and filter models, the ``type``
discriminators SAND needs on each of them, the public ``Literal`` aliases for
the values SAND accepts, and the rules that make a caller's payload safe to
keep and send: copy it so later edits cannot reach a frozen builder, tag the
discriminators the generated ``to_dict`` leaves out, and turn an object
reference into an ``ObjectIdentifier``. Nothing here builds a request or talks
to a client.
"""

from __future__ import annotations

from collections.abc import Mapping
from copy import deepcopy
from dataclasses import fields as dataclass_fields
from typing import Any, Literal, TypeAlias, cast

from .._generated.sand.models.filter_type_and import FilterTypeAnd
from .._generated.sand.models.filter_type_box import FilterTypeBox
from .._generated.sand.models.filter_type_date_range import FilterTypeDateRange
from .._generated.sand.models.filter_type_not import FilterTypeNot
from .._generated.sand.models.filter_type_or import FilterTypeOr
from .._generated.sand.models.filter_type_polygon import FilterTypePolygon
from .._generated.sand.models.filter_type_query import FilterTypeQuery
from .._generated.sand.models.filter_type_radius import FilterTypeRadius
from .._generated.sand.models.filter_type_range import FilterTypeRange
from .._generated.sand.models.filter_type_shape import FilterTypeShape
from .._generated.sand.models.filter_type_terms import FilterTypeTerms
from .._generated.sand.models.filter_type_type import FilterTypeType
from .._generated.sand.models.object_identifier import ObjectIdentifier
from .._generated.sand.models.query_type_and import QueryTypeAnd
from .._generated.sand.models.query_type_compound import QueryTypeCompound
from .._generated.sand.models.query_type_object import QueryTypeObject
from .._generated.sand.models.query_type_or import QueryTypeOr
from .._generated.sand.models.query_type_text import QueryTypeText
from .._generated.sand.models.selection import Selection
from .._generated.sand.types import UNSET, Unset
from ..errors import (
    InvalidSearchInputError,
)
from ..handles import raw_to_python

GeneratedQueryModel: TypeAlias = (
    QueryTypeAnd | QueryTypeCompound | QueryTypeObject | QueryTypeOr | QueryTypeText
)
GeneratedFilterModel: TypeAlias = (
    FilterTypeAnd
    | FilterTypeBox
    | FilterTypeDateRange
    | FilterTypeNot
    | FilterTypeOr
    | FilterTypePolygon
    | FilterTypeQuery
    | FilterTypeRadius
    | FilterTypeRange
    | FilterTypeShape
    | FilterTypeTerms
    | FilterTypeType
)

QueryModel = GeneratedQueryModel
FilterModel = GeneratedFilterModel

# ---------------------------------------------------------------------------
# Public Literal aliases
#
# These narrow the accepted vocabulary for parameters that SAND only honors a
# fixed set of values for. The Literal narrowing means callers passing a
# typo'd value get an IDE/mypy error at edit time instead of a server error
# at execution time. Runtime behavior is unchanged — Python's Literal is a
# typing construct only.
# ---------------------------------------------------------------------------
Language: TypeAlias = Literal["lucene", "sas"]
SearchMode: TypeAlias = Literal["standard", "synonym", "phonetic"]
DateAccuracy: TypeAlias = Literal["second", "minute", "hour", "day", "month", "year"]
GeoRelation: TypeAlias = Literal["contains", "disjoint", "intersects", "within"]
FacetMode: TypeAlias = Literal["filter", "global"]
OrderDirection: TypeAlias = Literal["ascending", "descending"]
SearchView: TypeAlias = Literal["summary", "table"]

QUERY_TYPES = (
    QueryTypeAnd,
    QueryTypeCompound,
    QueryTypeObject,
    QueryTypeOr,
    QueryTypeText,
)
FILTER_TYPES = (
    FilterTypeAnd,
    FilterTypeBox,
    FilterTypeDateRange,
    FilterTypeNot,
    FilterTypeOr,
    FilterTypePolygon,
    FilterTypeQuery,
    FilterTypeRadius,
    FilterTypeRange,
    FilterTypeShape,
    FilterTypeTerms,
    FilterTypeType,
)

QUERY_DISCRIMINATORS: dict[type[Any], str] = {
    QueryTypeAnd: "and",
    QueryTypeCompound: "compound",
    QueryTypeObject: "object",
    QueryTypeOr: "or",
    QueryTypeText: "text",
}

FILTER_DISCRIMINATORS: dict[type[Any], str] = {
    FilterTypeAnd: "and",
    FilterTypeBox: "box",
    FilterTypeDateRange: "dateRange",
    FilterTypeNot: "not",
    FilterTypeOr: "or",
    FilterTypePolygon: "polygon",
    FilterTypeQuery: "query",
    FilterTypeRadius: "radius",
    FilterTypeRange: "range",
    FilterTypeShape: "shape",
    FilterTypeTerms: "terms",
    FilterTypeType: "type",
}


def _snapshot_value(value: Any) -> Any:
    if hasattr(value, "to_dict"):
        return raw_to_python(value.to_dict())
    try:
        return _dataclass_snapshot(value)
    except TypeError:
        pass
    return raw_to_python(value)


def _dataclass_snapshot(
    value: Any, *, exclude: set[str] | frozenset[str] = frozenset()
) -> dict[str, Any]:
    return {
        item.name: _snapshot_value(getattr(value, item.name))
        for item in dataclass_fields(value)
        if item.name not in exclude
    }


def _apply_discriminator(model: Any, discriminator: str) -> Any:
    # The generated ``anyOf`` parsers hand back ``QueryTypeAnd`` /
    # ``FilterTypeAnd`` for any nested payload, with the payload's own ``type``
    # kept in ``additional_properties``. Stamping the class discriminator over
    # it turned a seeded ``text`` query into an ``and`` query.
    if "type" not in model:
        model["type"] = discriminator
    return model


def _tag_query_model(query: GeneratedQueryModel) -> GeneratedQueryModel:
    if isinstance(query, QueryTypeAnd):
        queries = getattr(query, "queries", UNSET)
        if not isinstance(queries, Unset):
            query.queries = [_tag_query_model(cast(GeneratedQueryModel, item)) for item in queries]
    elif isinstance(query, QueryTypeOr):
        queries = getattr(query, "queries", UNSET)
        if not isinstance(queries, Unset):
            query.queries = [_tag_query_model(cast(GeneratedQueryModel, item)) for item in queries]
    discriminator = QUERY_DISCRIMINATORS.get(type(query))
    if discriminator is not None:
        _apply_discriminator(query, discriminator)
    return query


def _tag_filter_model(filter_: GeneratedFilterModel) -> GeneratedFilterModel:
    if isinstance(filter_, FilterTypeAnd):
        filters = getattr(filter_, "filters", UNSET)
        if not isinstance(filters, Unset):
            filter_.filters = [
                _tag_filter_model(cast(GeneratedFilterModel, item)) for item in filters
            ]
    elif isinstance(filter_, FilterTypeOr):
        filters = getattr(filter_, "filters", UNSET)
        if not isinstance(filters, Unset):
            filter_.filters = [
                _tag_filter_model(cast(GeneratedFilterModel, item)) for item in filters
            ]
    elif isinstance(filter_, FilterTypeNot):
        inner = getattr(filter_, "filter_", UNSET)
        if not isinstance(inner, Unset):
            filter_.filter_ = _tag_filter_model(cast(GeneratedFilterModel, inner))
    elif isinstance(filter_, FilterTypeQuery):
        inner_query = getattr(filter_, "query", UNSET)
        if not isinstance(inner_query, Unset):
            filter_.query = _tag_query_model(cast(GeneratedQueryModel, inner_query))
    discriminator = FILTER_DISCRIMINATORS.get(type(filter_))
    if discriminator is not None:
        _apply_discriminator(filter_, discriminator)
    return filter_


def _tag_selection_model(selection: Selection) -> Selection:
    filter_ = getattr(selection, "filter_", UNSET)
    if not isinstance(filter_, Unset):
        selection.filter_ = _tag_filter_model(cast(GeneratedFilterModel, filter_))

    for attribute in ("include", "exclude"):
        member = getattr(selection, attribute, UNSET)
        if isinstance(member, Unset):
            continue
        query = getattr(member, "query", UNSET)
        if not isinstance(query, Unset):
            member.query = _tag_query_model(cast(GeneratedQueryModel, query))

    return selection


def _owned_input(value: Any) -> Any:
    """Copy a caller's mapping or generated model, so later edits to it cannot reach a builder.

    Args:
        value: A raw mapping, a generated SAND model, or an SDK expression.

    Returns:
        An independent copy of a mapping or generated model; SDK expressions,
        which are immutable, unchanged.
    """
    # The builders are documented as immutable, but from_request(),
    # selection() and the SelectionSpec builders stored the caller's dict or
    # model by reference. Reusing one base dict in a loop changed every search
    # already built from it.
    if isinstance(value, Mapping):
        return deepcopy(dict(value))
    if type(value).__module__.startswith("sasvi._generated"):
        # This went through ``from_dict(to_dict())``, and the generated
        # ``anyOf`` parsers try ``FilterTypeAnd``/``QueryTypeAnd`` first, which
        # accept any mapping, so a nested ``FilterTypeTerms`` came back as an
        # ``and`` filter and its ``type`` never reached the wire.
        return _copy_model(value)
    return value


def _copy_model(model: Any) -> Any:
    """Deep-copy a generated model without duplicating the ``UNSET`` sentinel.

    Args:
        model: A generated SAND model, possibly with nested models.

    Returns:
        An independent copy whose unset fields still hold the module's ``UNSET``.
    """
    # ``copy.deepcopy`` made a new ``Unset`` instance for every unset
    # field, and the generated ``to_dict`` emits a scalar whenever it ``is not
    # UNSET``, so every optional field the caller left unset was serialized
    # and the request body failed JSON encoding with a bare ``TypeError``.
    # The memo pins the sentinel to itself, which ``copy.deepcopy`` honours
    # before it copies anything.
    return deepcopy(model, {id(UNSET): UNSET})


def _deepcopy_to_dict(model: Any) -> dict[str, Any]:
    copied = _copy_model(model)
    if isinstance(copied, QUERY_TYPES):
        copied = _tag_query_model(cast(GeneratedQueryModel, copied))
    elif isinstance(copied, FILTER_TYPES):
        copied = _tag_filter_model(cast(GeneratedFilterModel, copied))
    elif isinstance(copied, Selection):
        copied = _tag_selection_model(copied)
    return cast(dict[str, Any], copied.to_dict())


def _normalize_identifier(identifier: ObjectIdentifier | tuple[str, str] | Any) -> ObjectIdentifier:
    if isinstance(identifier, ObjectIdentifier):
        return identifier
    if isinstance(identifier, tuple) and len(identifier) == 2:
        type_name, object_id = identifier
        return ObjectIdentifier(type_=str(type_name), id=str(object_id))

    type_name = getattr(identifier, "type", None)
    object_id = getattr(identifier, "id", None)
    if isinstance(type_name, str) and object_id is not None:
        return ObjectIdentifier(type_=type_name, id=str(object_id))

    entity_type_name = getattr(identifier, "entity_type_name", None)
    document_id = getattr(identifier, "document_id", None)
    if isinstance(entity_type_name, str) and document_id is not None:
        return ObjectIdentifier(type_=entity_type_name, id=str(document_id))

    document_type = getattr(identifier, "document_type", None)
    if isinstance(document_type, str) and document_id is not None:
        return ObjectIdentifier(type_=document_type, id=str(document_id))

    raise InvalidSearchInputError(
        "Expected an ObjectIdentifier, a (type, id) tuple, or an object exposing type/id"
    )
