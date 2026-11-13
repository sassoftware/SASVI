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
    from ..models.visualization_response_type_facets_group_facet import (
        VisualizationResponseTypeFacetsGroupFacet,
    )


T = TypeVar("T", bound="VisualizationResponseTypeFacetsGroup")


@_attrs_define
class VisualizationResponseTypeFacetsGroup:
    """The facets for a single object type.

    Attributes:
        object_type (str | Unset): The object type name. _all is used to denote global facets based on fields common to
            multiple types.
        facets (list[VisualizationResponseTypeFacetsGroupFacet] | Unset): The facets for the current type.
    """

    object_type: str | Unset = UNSET
    facets: list[VisualizationResponseTypeFacetsGroupFacet] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        object_type = self.object_type

        facets: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.facets, Unset):
            facets = []
            for facets_item_data in self.facets:
                facets_item = facets_item_data.to_dict()
                facets.append(facets_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if object_type is not UNSET:
            field_dict["objectType"] = object_type
        if facets is not UNSET:
            field_dict["facets"] = facets

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.visualization_response_type_facets_group_facet import (
            VisualizationResponseTypeFacetsGroupFacet,  # noqa: PLC0415
        )

        d = dict(src_dict)
        object_type = d.pop("objectType", UNSET)

        _facets = d.pop("facets", UNSET)
        if _facets is None:
            _facets = null_as_unset(cls.__name__, "facets")
        facets: list[VisualizationResponseTypeFacetsGroupFacet] | Unset = UNSET
        if _facets is not UNSET:
            facets = []
            for facets_item_data in _facets:
                facets_item = VisualizationResponseTypeFacetsGroupFacet.from_dict(facets_item_data)

                facets.append(facets_item)

        visualization_response_type_facets_group = cls(
            object_type=object_type,
            facets=facets,
        )

        visualization_response_type_facets_group.additional_properties = d
        return visualization_response_type_facets_group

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
