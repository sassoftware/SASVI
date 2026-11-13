# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.assisted_search_request_visualization_type import (
    AssistedSearchRequestVisualizationType,
    check_assisted_search_request_visualization_type,
)
from .._tolerant import null_as_unset
from ..types import UNSET, Unset

T = TypeVar("T", bound="AssistedSearchRequest")


@_attrs_define
class AssistedSearchRequest:
    """The request to /assistedSearches when generating a search request based on a natural language query.

    Attributes:
        version (int | Unset): The representation version (1).
        types (list[str] | Unset): The optional list of type names for the object types to be searched. If missing, all
            types are searched.
        query (str | Unset): The natural language query that Generative AI will convert to one or more Lucene text
            queries.
        visualization_type (AssistedSearchRequestVisualizationType | Unset): The optional type of visualization to use
            in the generated search request.
    """

    version: int | Unset = UNSET
    types: list[str] | Unset = UNSET
    query: str | Unset = UNSET
    visualization_type: AssistedSearchRequestVisualizationType | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        version = self.version

        types: list[str] | Unset = UNSET
        if not isinstance(self.types, Unset):
            types = self.types

        query = self.query

        visualization_type: str | Unset = UNSET
        if not isinstance(self.visualization_type, Unset):
            visualization_type = self.visualization_type

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if version is not UNSET:
            field_dict["version"] = version
        if types is not UNSET:
            field_dict["types"] = types
        if query is not UNSET:
            field_dict["query"] = query
        if visualization_type is not UNSET:
            field_dict["visualizationType"] = visualization_type

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        version = d.pop("version", UNSET)

        types = cast(list[str], d.pop("types", UNSET))

        query = d.pop("query", UNSET)

        _visualization_type = d.pop("visualizationType", UNSET)
        if _visualization_type is None:
            _visualization_type = null_as_unset(cls.__name__, "visualizationType")
        visualization_type: AssistedSearchRequestVisualizationType | Unset
        if isinstance(_visualization_type, Unset):
            visualization_type = UNSET
        else:
            visualization_type = check_assisted_search_request_visualization_type(
                _visualization_type
            )

        assisted_search_request = cls(
            version=version,
            types=types,
            query=query,
            visualization_type=visualization_type,
        )

        assisted_search_request.additional_properties = d
        return assisted_search_request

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
