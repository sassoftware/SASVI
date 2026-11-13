# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from .._tolerant import null_as_unset
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.query_type_compound import QueryTypeCompound
    from ..models.query_type_object import QueryTypeObject
    from ..models.query_type_or import QueryTypeOr
    from ..models.query_type_text import QueryTypeText


T = TypeVar("T", bound="QueryTypeAnd")


@_attrs_define
class QueryTypeAnd:
    """This query combines two or more query objects using a Boolean AND operation thereby creating the intersection of
    their individual search results.

        Attributes:
            queries (list[QueryTypeAnd | QueryTypeCompound | QueryTypeObject | QueryTypeOr | QueryTypeText] | Unset): The
                query objects to combine.
    """

    queries: (
        list[QueryTypeAnd | QueryTypeCompound | QueryTypeObject | QueryTypeOr | QueryTypeText]
        | Unset
    ) = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.query_type_compound import QueryTypeCompound  # noqa: PLC0415
        from ..models.query_type_object import QueryTypeObject  # noqa: PLC0415
        from ..models.query_type_or import QueryTypeOr  # noqa: PLC0415

        queries: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.queries, Unset):
            queries = []
            for queries_item_data in self.queries:
                queries_item: dict[str, Any]
                if isinstance(queries_item_data, QueryTypeAnd):
                    queries_item = queries_item_data.to_dict()
                elif isinstance(queries_item_data, QueryTypeCompound):
                    queries_item = queries_item_data.to_dict()
                elif isinstance(queries_item_data, QueryTypeObject):
                    queries_item = queries_item_data.to_dict()
                elif isinstance(queries_item_data, QueryTypeOr):
                    queries_item = queries_item_data.to_dict()
                else:
                    queries_item = queries_item_data.to_dict()

                queries.append(queries_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if queries is not UNSET:
            field_dict["queries"] = queries

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.query_type_compound import QueryTypeCompound  # noqa: PLC0415
        from ..models.query_type_object import QueryTypeObject  # noqa: PLC0415
        from ..models.query_type_or import QueryTypeOr  # noqa: PLC0415
        from ..models.query_type_text import QueryTypeText  # noqa: PLC0415

        d = dict(src_dict)
        _queries = d.pop("queries", UNSET)
        if _queries is None:
            _queries = null_as_unset(cls.__name__, "queries")
        queries: (
            list[QueryTypeAnd | QueryTypeCompound | QueryTypeObject | QueryTypeOr | QueryTypeText]
            | Unset
        ) = UNSET
        if _queries is not UNSET:
            queries = []
            for queries_item_data in _queries:

                def _parse_queries_item(
                    data: object,
                ) -> (
                    QueryTypeAnd | QueryTypeCompound | QueryTypeObject | QueryTypeOr | QueryTypeText
                ):
                    try:
                        if not isinstance(data, dict):
                            raise TypeError()
                        componentsschemasquery_type_0 = QueryTypeAnd.from_dict(data)

                        return componentsschemasquery_type_0
                    except (TypeError, ValueError, AttributeError, KeyError):
                        pass
                    try:
                        if not isinstance(data, dict):
                            raise TypeError()
                        componentsschemasquery_type_1 = QueryTypeCompound.from_dict(data)

                        return componentsschemasquery_type_1
                    except (TypeError, ValueError, AttributeError, KeyError):
                        pass
                    try:
                        if not isinstance(data, dict):
                            raise TypeError()
                        componentsschemasquery_type_2 = QueryTypeObject.from_dict(data)

                        return componentsschemasquery_type_2
                    except (TypeError, ValueError, AttributeError, KeyError):
                        pass
                    try:
                        if not isinstance(data, dict):
                            raise TypeError()
                        componentsschemasquery_type_3 = QueryTypeOr.from_dict(data)

                        return componentsschemasquery_type_3
                    except (TypeError, ValueError, AttributeError, KeyError):
                        pass
                    if not isinstance(data, dict):
                        raise TypeError()
                    componentsschemasquery_type_4 = QueryTypeText.from_dict(data)

                    return componentsschemasquery_type_4

                queries_item = _parse_queries_item(queries_item_data)

                queries.append(queries_item)

        query_type_and = cls(
            queries=queries,
        )

        query_type_and.additional_properties = d
        return query_type_and

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> Any:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: Any) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
