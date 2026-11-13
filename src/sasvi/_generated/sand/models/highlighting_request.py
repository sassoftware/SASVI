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
    from ..models.highlighting_request_child_entity_highlighting_parameters import (
        HighlightingRequestChildEntityHighlightingParameters,
    )
    from ..models.query_type_and import QueryTypeAnd
    from ..models.query_type_compound import QueryTypeCompound
    from ..models.query_type_object import QueryTypeObject
    from ..models.query_type_or import QueryTypeOr
    from ..models.query_type_text import QueryTypeText


T = TypeVar("T", bound="HighlightingRequest")


@_attrs_define
class HighlightingRequest:
    """The request to /highlighting for generating highlighting snippets for a single object based on a given query

    Attributes:
        version (int | Unset): The representation version (1).
        type_ (str | Unset): The type of the object.
        id (str | Unset): The identifier of the object.
        query (QueryTypeAnd | QueryTypeCompound | QueryTypeObject | QueryTypeOr | QueryTypeText | Unset): The different
            query types that can be used to search for objects. See specific query definitions for more details.
        include_field_highlighting (bool | Unset): Whether to include highlighting snippets for the top-level fields.
        default_child_entity_limit (int | Unset): The default limit for child object types. The value of this parameter
            is used if there is no specific limit in childEntityHighlightingParameters. Setting this parameter to 0 excludes
            highlighting for child objects from the response. The default value is 10.
        child_entity_highlighting_parameters (HighlightingRequestChildEntityHighlightingParameters | Unset): The
            parameters for each child object type keyed by child object type name.
    """

    version: int | Unset = UNSET
    type_: str | Unset = UNSET
    id: str | Unset = UNSET
    query: (
        QueryTypeAnd | QueryTypeCompound | QueryTypeObject | QueryTypeOr | QueryTypeText | Unset
    ) = UNSET
    include_field_highlighting: bool | Unset = UNSET
    default_child_entity_limit: int | Unset = UNSET
    child_entity_highlighting_parameters: (
        HighlightingRequestChildEntityHighlightingParameters | Unset
    ) = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.query_type_and import QueryTypeAnd  # noqa: PLC0415
        from ..models.query_type_compound import QueryTypeCompound  # noqa: PLC0415
        from ..models.query_type_object import QueryTypeObject  # noqa: PLC0415
        from ..models.query_type_or import QueryTypeOr  # noqa: PLC0415

        version = self.version

        type_ = self.type_

        id = self.id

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

        include_field_highlighting = self.include_field_highlighting

        default_child_entity_limit = self.default_child_entity_limit

        child_entity_highlighting_parameters: dict[str, Any] | Unset = UNSET
        if not isinstance(self.child_entity_highlighting_parameters, Unset):
            child_entity_highlighting_parameters = (
                self.child_entity_highlighting_parameters.to_dict()
            )

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if version is not UNSET:
            field_dict["version"] = version
        if type_ is not UNSET:
            field_dict["type"] = type_
        if id is not UNSET:
            field_dict["id"] = id
        if query is not UNSET:
            field_dict["query"] = query
        if include_field_highlighting is not UNSET:
            field_dict["includeFieldHighlighting"] = include_field_highlighting
        if default_child_entity_limit is not UNSET:
            field_dict["defaultChildEntityLimit"] = default_child_entity_limit
        if child_entity_highlighting_parameters is not UNSET:
            field_dict["childEntityHighlightingParameters"] = child_entity_highlighting_parameters

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.highlighting_request_child_entity_highlighting_parameters import (
            HighlightingRequestChildEntityHighlightingParameters,  # noqa: PLC0415
        )
        from ..models.query_type_and import QueryTypeAnd  # noqa: PLC0415
        from ..models.query_type_compound import QueryTypeCompound  # noqa: PLC0415
        from ..models.query_type_object import QueryTypeObject  # noqa: PLC0415
        from ..models.query_type_or import QueryTypeOr  # noqa: PLC0415
        from ..models.query_type_text import QueryTypeText  # noqa: PLC0415

        d = dict(src_dict)
        version = d.pop("version", UNSET)

        type_ = d.pop("type", UNSET)

        id = d.pop("id", UNSET)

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

        include_field_highlighting = d.pop("includeFieldHighlighting", UNSET)

        default_child_entity_limit = d.pop("defaultChildEntityLimit", UNSET)

        _child_entity_highlighting_parameters = d.pop("childEntityHighlightingParameters", UNSET)
        if _child_entity_highlighting_parameters is None:
            _child_entity_highlighting_parameters = null_as_unset(cls.__name__, "childEntityHighlightingParameters")
        child_entity_highlighting_parameters: (
            HighlightingRequestChildEntityHighlightingParameters | Unset
        )
        if isinstance(_child_entity_highlighting_parameters, Unset):
            child_entity_highlighting_parameters = UNSET
        else:
            child_entity_highlighting_parameters = (
                HighlightingRequestChildEntityHighlightingParameters.from_dict(
                    _child_entity_highlighting_parameters
                )
            )

        highlighting_request = cls(
            version=version,
            type_=type_,
            id=id,
            query=query,
            include_field_highlighting=include_field_highlighting,
            default_child_entity_limit=default_child_entity_limit,
            child_entity_highlighting_parameters=child_entity_highlighting_parameters,
        )

        highlighting_request.additional_properties = d
        return highlighting_request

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
