# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="AssistedSearchVisualizationTypeRequest")


@_attrs_define
class AssistedSearchVisualizationTypeRequest:
    """The request to /assistedSearches/VisualizationType when determining the appropriate type of visualization for a
    natural language query.

        Attributes:
            version (int | Unset): The representation version (1).
            types (list[str] | Unset): The optional list of type names for the object types to be searched. If missing, all
                types are searched.
            query (str | Unset): The natural language query that Generative AI will use to determine the visualization type.
    """

    version: int | Unset = UNSET
    types: list[str] | Unset = UNSET
    query: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        version = self.version

        types: list[str] | Unset = UNSET
        if not isinstance(self.types, Unset):
            types = self.types

        query = self.query

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if version is not UNSET:
            field_dict["version"] = version
        if types is not UNSET:
            field_dict["types"] = types
        if query is not UNSET:
            field_dict["query"] = query

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        version = d.pop("version", UNSET)

        types = cast(list[str], d.pop("types", UNSET))

        query = d.pop("query", UNSET)

        assisted_search_visualization_type_request = cls(
            version=version,
            types=types,
            query=query,
        )

        assisted_search_visualization_type_request.additional_properties = d
        return assisted_search_visualization_type_request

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
