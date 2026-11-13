# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.visualization_request_type import (
    VisualizationRequestType,
    check_visualization_request_type,
)
from ..models.visualization_request_type_facets_mode import (
    VisualizationRequestTypeFacetsMode,
    check_visualization_request_type_facets_mode,
)
from .._tolerant import null_as_unset
from ..types import UNSET, Unset

T = TypeVar("T", bound="VisualizationRequestTypeFacets")


@_attrs_define
class VisualizationRequestTypeFacets:
    """The request parameters for the Facets visualization that presents various facets for each object type found in the
    search. Each facet includes the hit counts per field value (or range of field values for numerical and date fields).
    Before this visualization can be requested, an administrator needs to define the facets for each type via the
    /admin/config endpoint.

        Attributes:
            type_ (VisualizationRequestType | Unset): The type of visualization. The value of this property determines which
                other properties are expected.
            types (list[str] | Unset): The optional list of type names for restricting the facets that are returned. If
                missing, facets will be returned for all types found by the search.
            mode (VisualizationRequestTypeFacetsMode | Unset): The Facets visualization mode. Accepted values are filter
                (highlights which filters are being used to drill into the results) and selection (highlights which filters are
                being used to mark results as selected).
    """

    type_: VisualizationRequestType | Unset = UNSET
    types: list[str] | Unset = UNSET
    mode: VisualizationRequestTypeFacetsMode | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        type_: str | Unset = UNSET
        if not isinstance(self.type_, Unset):
            type_ = self.type_

        types: list[str] | Unset = UNSET
        if not isinstance(self.types, Unset):
            types = self.types

        mode: str | Unset = UNSET
        if not isinstance(self.mode, Unset):
            mode = self.mode

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if type_ is not UNSET:
            field_dict["type"] = type_
        if types is not UNSET:
            field_dict["types"] = types
        if mode is not UNSET:
            field_dict["mode"] = mode

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        _type_ = d.pop("type", UNSET)
        if _type_ is None:
            _type_ = null_as_unset(cls.__name__, "type")
        type_: VisualizationRequestType | Unset
        if isinstance(_type_, Unset):
            type_ = UNSET
        else:
            type_ = check_visualization_request_type(_type_)

        types = cast(list[str], d.pop("types", UNSET))

        _mode = d.pop("mode", UNSET)
        if _mode is None:
            _mode = null_as_unset(cls.__name__, "mode")
        mode: VisualizationRequestTypeFacetsMode | Unset
        if isinstance(_mode, Unset):
            mode = UNSET
        else:
            mode = check_visualization_request_type_facets_mode(_mode)

        visualization_request_type_facets = cls(
            type_=type_,
            types=types,
            mode=mode,
        )

        visualization_request_type_facets.additional_properties = d
        return visualization_request_type_facets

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
