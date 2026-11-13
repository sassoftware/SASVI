# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="VisualizationResponseTypeFacetsGroupFacetTypeBucket")


@_attrs_define
class VisualizationResponseTypeFacetsGroupFacetTypeBucket:
    """A bucket for the type facet.

    Attributes:
        type_ (str | Unset): The object type name.
        type_label (str | Unset): The localized display name for the type.
        hit_count (int | Unset): The number of hits for the current type.
        selected_hit_count (int | Unset): The subset of hits for the current type that match the selection criteria in
            the search request.
        selected (bool | Unset): True if the search request included a filter on the current type.
    """

    type_: str | Unset = UNSET
    type_label: str | Unset = UNSET
    hit_count: int | Unset = UNSET
    selected_hit_count: int | Unset = UNSET
    selected: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        type_ = self.type_

        type_label = self.type_label

        hit_count = self.hit_count

        selected_hit_count = self.selected_hit_count

        selected = self.selected

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if type_ is not UNSET:
            field_dict["type"] = type_
        if type_label is not UNSET:
            field_dict["typeLabel"] = type_label
        if hit_count is not UNSET:
            field_dict["hitCount"] = hit_count
        if selected_hit_count is not UNSET:
            field_dict["selectedHitCount"] = selected_hit_count
        if selected is not UNSET:
            field_dict["selected"] = selected

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        type_ = d.pop("type", UNSET)

        type_label = d.pop("typeLabel", UNSET)

        hit_count = d.pop("hitCount", UNSET)

        selected_hit_count = d.pop("selectedHitCount", UNSET)

        selected = d.pop("selected", UNSET)

        visualization_response_type_facets_group_facet_type_bucket = cls(
            type_=type_,
            type_label=type_label,
            hit_count=hit_count,
            selected_hit_count=selected_hit_count,
            selected=selected,
        )

        visualization_response_type_facets_group_facet_type_bucket.additional_properties = d
        return visualization_response_type_facets_group_facet_type_bucket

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
