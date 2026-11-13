# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.query_type_and import QueryTypeAnd
    from ..models.query_type_compound import QueryTypeCompound
    from ..models.query_type_object import QueryTypeObject
    from ..models.query_type_or import QueryTypeOr
    from ..models.query_type_text import QueryTypeText


T = TypeVar("T", bound="FilterTypeQuery")


@_attrs_define
class FilterTypeQuery:
    """Filters objects based on the given query. Objects matching the query is included in the search results.

    Attributes:
        query (QueryTypeAnd | QueryTypeCompound | QueryTypeObject | QueryTypeOr | QueryTypeText | Unset): The different
            query types that can be used to search for objects. See specific query definitions for more details.
    """

    query: (
        QueryTypeAnd | QueryTypeCompound | QueryTypeObject | QueryTypeOr | QueryTypeText | Unset
    ) = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.query_type_and import QueryTypeAnd  # noqa: PLC0415
        from ..models.query_type_compound import QueryTypeCompound  # noqa: PLC0415
        from ..models.query_type_object import QueryTypeObject  # noqa: PLC0415
        from ..models.query_type_or import QueryTypeOr  # noqa: PLC0415

        query: dict[str, Any] | Unset
        if isinstance(self.query, Unset):
            query = UNSET
        elif isinstance(self.query, QueryTypeAnd):
            query = self.query.to_dict()
        elif isinstance(self.query, QueryTypeCompound):
            query = self.query.to_dict()
        elif isinstance(self.query, QueryTypeObject):
            query = self.query.to_dict()
        elif isinstance(self.query, QueryTypeOr):
            query = self.query.to_dict()
        else:
            query = self.query.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if query is not UNSET:
            field_dict["query"] = query

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.query_type_and import QueryTypeAnd  # noqa: PLC0415
        from ..models.query_type_compound import QueryTypeCompound  # noqa: PLC0415
        from ..models.query_type_object import QueryTypeObject  # noqa: PLC0415
        from ..models.query_type_or import QueryTypeOr  # noqa: PLC0415
        from ..models.query_type_text import QueryTypeText  # noqa: PLC0415

        d = dict(src_dict)

        def _parse_query(
            data: object,
        ) -> (
            QueryTypeAnd | QueryTypeCompound | QueryTypeObject | QueryTypeOr | QueryTypeText | Unset
        ):
            if isinstance(data, Unset):
                return data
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

        query = _parse_query(d.pop("query", UNSET))

        filter_type_query = cls(
            query=query,
        )

        filter_type_query.additional_properties = d
        return filter_type_query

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
