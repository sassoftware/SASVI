# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Selection input: which objects a graph operation includes or deselects.

Owns ``SelectionSpec`` and the coercion of every accepted selection input into
the SAND ``selection`` payload.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from copy import deepcopy
from dataclasses import dataclass, replace
from typing import Any, TypeAlias

from .._generated.sand.models.object_identifier import ObjectIdentifier
from .._generated.sand.models.selection import Selection
from .._typing import JsonObject
from ..errors import (
    InvalidSearchInputError,
)
from ._expressions import (
    FilterExpr,
    QueryExpr,
    _coerce_filter_expr,
    _coerce_filter_payload,
    _coerce_query_expr,
    _coerce_query_payload,
    _combine_filter,
    _combine_query,
)
from ._wire import (
    GeneratedFilterModel,
    GeneratedQueryModel,
    _dataclass_snapshot,
    _deepcopy_to_dict,
    _normalize_identifier,
    _owned_input,
)


@dataclass(frozen=True)
class SelectionSpec:
    """Immutable builder for SAND selection include / deselect rules.

    All composition methods are **additive**:

    * :meth:`filter` AND-combines new filter clauses with the existing one.
    * :meth:`include` and :meth:`deselect` append ids and compound values, and
      AND-combine query clauses across repeated calls.

    Note: SAND's wire payload still has an ``exclude`` field. The SDK
    surface uses :meth:`deselect` so the verb doesn't collide with
    ``Search.exclude`` (which negates a filter). The on-wire shape is
    unchanged.
    """

    filter_: FilterExpr | GeneratedFilterModel | Mapping[str, Any] | None = None
    include_query: QueryExpr | GeneratedQueryModel | Mapping[str, Any] | None = None
    include_ids: tuple[ObjectIdentifier, ...] = ()
    include_compound_values: tuple[str, ...] = ()
    deselect_query: QueryExpr | GeneratedQueryModel | Mapping[str, Any] | None = None
    deselect_ids: tuple[ObjectIdentifier, ...] = ()
    deselect_compound_values: tuple[str, ...] = ()

    def filter(
        self,
        filter_: FilterExpr | GeneratedFilterModel | Mapping[str, Any],
    ) -> SelectionSpec:
        """AND-combine the supplied filter with the existing selection filter.

        Args:
            filter_: Filter to add, as an ``F.*`` expression, a generated
                filter model, or a raw mapping. A mapping or model is copied,
                so later edits to it do not reach the spec.

        Returns:
            A new spec with the combined filter; this one is unchanged.
        """
        filter_ = _owned_input(filter_)
        combined: FilterExpr | GeneratedFilterModel | Mapping[str, Any]
        if self.filter_ is None:
            combined = filter_
        else:
            combined = _combine_filter(_coerce_filter_expr(self.filter_), filter_)
        return replace(self, filter_=combined)

    def include(
        self,
        *,
        query: QueryExpr | GeneratedQueryModel | Mapping[str, Any] | None = None,
        ids: Sequence[ObjectIdentifier | tuple[str, str] | Any] | None = None,
        compound_values: Sequence[str] | None = None,
    ) -> SelectionSpec:
        """Append include clauses to the selection.

        Repeated calls accumulate. Query clauses AND-combine across calls;
        ids and compound values append in order.

        Args:
            query: Query whose matches are included, as a ``Q.*``
                expression, a generated query model, or a raw mapping.
            ids: Objects to include, as ``ObjectIdentifier`` values,
                ``(type, id)`` tuples, or objects exposing a type and id.
            compound_values: Compound values to include.

        Returns:
            A new spec with the clauses added; this one is unchanged.

        Raises:
            InvalidSearchInputError: When an entry in ``ids`` is not an
                ``ObjectIdentifier``, a ``(type, id)`` tuple, or an object
                exposing a type and id.
        """
        query = _owned_input(query)
        merged_query = self.include_query
        if query is not None:
            merged_query = (
                query
                if merged_query is None
                else _combine_query(_coerce_query_expr(merged_query), query)
            )
        return replace(
            self,
            include_query=merged_query,
            include_ids=self.include_ids + tuple(_normalize_identifier(item) for item in ids or ()),
            include_compound_values=self.include_compound_values + tuple(compound_values or ()),
        )

    def deselect(
        self,
        *,
        query: QueryExpr | GeneratedQueryModel | Mapping[str, Any] | None = None,
        ids: Sequence[ObjectIdentifier | tuple[str, str] | Any] | None = None,
        compound_values: Sequence[str] | None = None,
    ) -> SelectionSpec:
        """Append deselect clauses to the selection.

        Same additive semantics as :meth:`include`: query AND-combines, ids
        and compound values append. Compiles to SAND's on-wire ``exclude``
        field. The SDK renames the verb to keep it distinct from
        :meth:`Search.exclude` (which negates a filter).

        Args:
            query: Query whose matches are deselected, as a ``Q.*``
                expression, a generated query model, or a raw mapping.
            ids: Objects to deselect, as ``ObjectIdentifier`` values,
                ``(type, id)`` tuples, or objects exposing a type and id.
            compound_values: Compound values to deselect.

        Returns:
            A new spec with the clauses added; this one is unchanged.

        Raises:
            InvalidSearchInputError: When an entry in ``ids`` is not an
                ``ObjectIdentifier``, a ``(type, id)`` tuple, or an object
                exposing a type and id.
        """
        query = _owned_input(query)
        merged_query = self.deselect_query
        if query is not None:
            merged_query = (
                query
                if merged_query is None
                else _combine_query(_coerce_query_expr(merged_query), query)
            )
        return replace(
            self,
            deselect_query=merged_query,
            deselect_ids=self.deselect_ids
            + tuple(_normalize_identifier(item) for item in ids or ()),
            deselect_compound_values=self.deselect_compound_values + tuple(compound_values or ()),
        )

    def to_payload(self) -> JsonObject:
        """Return the selection as a plain payload dictionary."""
        payload: dict[str, Any] = {}
        filter_payload = _coerce_filter_payload(self.filter_)
        if filter_payload is not None:
            payload["filter"] = filter_payload

        include_payload = _selection_query_payload(
            self.include_query,
            self.include_ids,
            self.include_compound_values,
        )
        if include_payload is not None:
            payload["include"] = include_payload

        deselect_payload = _selection_query_payload(
            self.deselect_query,
            self.deselect_ids,
            self.deselect_compound_values,
        )
        if deselect_payload is not None:
            payload["exclude"] = deselect_payload
        return payload

    def to_dict(self) -> JsonObject:
        """Return a constructor-shaped snapshot of the selection spec."""
        return _dataclass_snapshot(self)

    def raw_dict(self) -> JsonObject:
        """Return the SAND selection payload."""
        return self.to_payload()


SelectionInput: TypeAlias = SelectionSpec | Selection | Mapping[str, Any]


def _selection_query_payload(
    query: QueryExpr | GeneratedQueryModel | Mapping[str, Any] | None,
    ids: Sequence[ObjectIdentifier] | None,
    compound_values: Sequence[str] | None,
) -> dict[str, Any] | None:
    payload: dict[str, Any] = {}
    query_payload = _coerce_query_payload(query)
    if query_payload is not None:
        payload["query"] = query_payload
    if ids:
        payload["objectIds"] = [identifier.to_dict() for identifier in ids]
    if compound_values:
        payload["compoundValues"] = list(compound_values)
    return payload or None


def _coerce_selection_payload(value: SelectionInput | None) -> dict[str, Any] | None:
    if value is None:
        return None
    if isinstance(value, SelectionSpec):
        return value.to_payload()
    if isinstance(value, Selection):
        return _deepcopy_to_dict(value)
    if isinstance(value, Mapping):
        return deepcopy(dict(value))
    raise InvalidSearchInputError("Expected a selection spec, generated Selection, or mapping")
