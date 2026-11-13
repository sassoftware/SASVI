# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="VisualizationResponseTypeFacetsGroupFacetNumericalRange")


@_attrs_define
class VisualizationResponseTypeFacetsGroupFacetNumericalRange:
    """The results for a pre-configured numerical range.

    Attributes:
        description (str | Unset): The description of this range.
        id (str | Unset): The id of this range.
        gt (float | Unset): The optional greater than value.
        gte (float | Unset): The optional greater than or equal to value.
        lt (float | Unset): The optional less than value.
        lte (float | Unset): The optional less than or equal to value.
        hit_count (int | Unset): The number of hits for the current range.
        selected_hit_count (int | Unset): The subset of hits for the current range that match the selection criteria in
            the search request.
        selected (bool | Unset): True if the search request included a filter for this range.
    """

    description: str | Unset = UNSET
    id: str | Unset = UNSET
    gt: float | Unset = UNSET
    gte: float | Unset = UNSET
    lt: float | Unset = UNSET
    lte: float | Unset = UNSET
    hit_count: int | Unset = UNSET
    selected_hit_count: int | Unset = UNSET
    selected: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        description = self.description

        id = self.id

        gt = self.gt

        gte = self.gte

        lt = self.lt

        lte = self.lte

        hit_count = self.hit_count

        selected_hit_count = self.selected_hit_count

        selected = self.selected

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if description is not UNSET:
            field_dict["description"] = description
        if id is not UNSET:
            field_dict["id"] = id
        if gt is not UNSET:
            field_dict["gt"] = gt
        if gte is not UNSET:
            field_dict["gte"] = gte
        if lt is not UNSET:
            field_dict["lt"] = lt
        if lte is not UNSET:
            field_dict["lte"] = lte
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
        description = d.pop("description", UNSET)

        id = d.pop("id", UNSET)

        gt = d.pop("gt", UNSET)

        gte = d.pop("gte", UNSET)

        lt = d.pop("lt", UNSET)

        lte = d.pop("lte", UNSET)

        hit_count = d.pop("hitCount", UNSET)

        selected_hit_count = d.pop("selectedHitCount", UNSET)

        selected = d.pop("selected", UNSET)

        visualization_response_type_facets_group_facet_numerical_range = cls(
            description=description,
            id=id,
            gt=gt,
            gte=gte,
            lt=lt,
            lte=lte,
            hit_count=hit_count,
            selected_hit_count=selected_hit_count,
            selected=selected,
        )

        visualization_response_type_facets_group_facet_numerical_range.additional_properties = d
        return visualization_response_type_facets_group_facet_numerical_range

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
