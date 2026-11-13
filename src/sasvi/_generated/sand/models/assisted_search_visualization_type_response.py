# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.assisted_search_visualization_type_response_visualization_type import (
    AssistedSearchVisualizationTypeResponseVisualizationType,
    check_assisted_search_visualization_type_response_visualization_type,
)
from .._tolerant import null_as_unset
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.error_2 import Error2


T = TypeVar("T", bound="AssistedSearchVisualizationTypeResponse")


@_attrs_define
class AssistedSearchVisualizationTypeResponse:
    """The response from /assistedSearches/visualizationType containing the visualization type to use in the request to
    /assistedSearches.

        Attributes:
            version (int | Unset): The representation version (1).
            types (list[str] | Unset): The list of object type names from the request.
            query (str | Unset): The natural language query from the request.
            visualization_type (AssistedSearchVisualizationTypeResponseVisualizationType | Unset): The type of visualization
                to use in the request to /assistedSearches.
            errors (list[Error2] | Unset): Any information or error messages while determining the visualization type.
    """

    version: int | Unset = UNSET
    types: list[str] | Unset = UNSET
    query: str | Unset = UNSET
    visualization_type: AssistedSearchVisualizationTypeResponseVisualizationType | Unset = UNSET
    errors: list[Error2] | Unset = UNSET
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

        errors: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.errors, Unset):
            errors = []
            for errors_item_data in self.errors:
                errors_item = errors_item_data.to_dict()
                errors.append(errors_item)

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
        if errors is not UNSET:
            field_dict["errors"] = errors

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.error_2 import Error2  # noqa: PLC0415

        d = dict(src_dict)
        version = d.pop("version", UNSET)

        types = cast(list[str], d.pop("types", UNSET))

        query = d.pop("query", UNSET)

        _visualization_type = d.pop("visualizationType", UNSET)
        if _visualization_type is None:
            _visualization_type = null_as_unset(cls.__name__, "visualizationType")
        visualization_type: AssistedSearchVisualizationTypeResponseVisualizationType | Unset
        if isinstance(_visualization_type, Unset):
            visualization_type = UNSET
        else:
            visualization_type = (
                check_assisted_search_visualization_type_response_visualization_type(
                    _visualization_type
                )
            )

        _errors = d.pop("errors", UNSET)
        if _errors is None:
            _errors = null_as_unset(cls.__name__, "errors")
        errors: list[Error2] | Unset = UNSET
        if _errors is not UNSET:
            errors = []
            for errors_item_data in _errors:
                errors_item = Error2.from_dict(errors_item_data)

                errors.append(errors_item)

        assisted_search_visualization_type_response = cls(
            version=version,
            types=types,
            query=query,
            visualization_type=visualization_type,
            errors=errors,
        )

        assisted_search_visualization_type_response.additional_properties = d
        return assisted_search_visualization_type_response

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
