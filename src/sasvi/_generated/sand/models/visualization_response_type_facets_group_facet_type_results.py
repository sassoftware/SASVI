# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.visualization_response_type_facets_group_facet_type import (
    VisualizationResponseTypeFacetsGroupFacetType,
    check_visualization_response_type_facets_group_facet_type,
)
from .._tolerant import null_as_unset
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.visualization_response_type_facets_group_facet_type_bucket import (
        VisualizationResponseTypeFacetsGroupFacetTypeBucket,
    )


T = TypeVar("T", bound="VisualizationResponseTypeFacetsGroupFacetTypeResults")


@_attrs_define
class VisualizationResponseTypeFacetsGroupFacetTypeResults:
    """A group of type facet results.

    Attributes:
        type_ (VisualizationResponseTypeFacetsGroupFacetType | Unset): The type of this facet object. The value of this
            property determines which other properties are expected.
        hit_count (int | Unset): The number of hits relevant to this facet.
        selected_hit_count (int | Unset): The subset of hits relevant to this facet that match the selection criteria in
            the search request.
        display_limit (int | Unset): A limit on the number of buckets to display in a UI should the buckets list be
            greater than this limit. Intended to be set by the administrator if screen space is limited. There is a
            separately configurable hard limit to restrict the number of buckets returned.
        buckets (list[VisualizationResponseTypeFacetsGroupFacetTypeBucket] | Unset): The results for this facet.
    """

    type_: VisualizationResponseTypeFacetsGroupFacetType | Unset = UNSET
    hit_count: int | Unset = UNSET
    selected_hit_count: int | Unset = UNSET
    display_limit: int | Unset = UNSET
    buckets: list[VisualizationResponseTypeFacetsGroupFacetTypeBucket] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        type_: str | Unset = UNSET
        if not isinstance(self.type_, Unset):
            type_ = self.type_

        hit_count = self.hit_count

        selected_hit_count = self.selected_hit_count

        display_limit = self.display_limit

        buckets: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.buckets, Unset):
            buckets = []
            for buckets_item_data in self.buckets:
                buckets_item = buckets_item_data.to_dict()
                buckets.append(buckets_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if type_ is not UNSET:
            field_dict["type"] = type_
        if hit_count is not UNSET:
            field_dict["hitCount"] = hit_count
        if selected_hit_count is not UNSET:
            field_dict["selectedHitCount"] = selected_hit_count
        if display_limit is not UNSET:
            field_dict["displayLimit"] = display_limit
        if buckets is not UNSET:
            field_dict["buckets"] = buckets

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.visualization_response_type_facets_group_facet_type_bucket import (
            VisualizationResponseTypeFacetsGroupFacetTypeBucket,  # noqa: PLC0415
        )

        d = dict(src_dict)
        _type_ = d.pop("type", UNSET)
        if _type_ is None:
            _type_ = null_as_unset(cls.__name__, "type")
        type_: VisualizationResponseTypeFacetsGroupFacetType | Unset
        if isinstance(_type_, Unset):
            type_ = UNSET
        else:
            type_ = check_visualization_response_type_facets_group_facet_type(_type_)

        hit_count = d.pop("hitCount", UNSET)

        selected_hit_count = d.pop("selectedHitCount", UNSET)

        display_limit = d.pop("displayLimit", UNSET)

        _buckets = d.pop("buckets", UNSET)
        if _buckets is None:
            _buckets = null_as_unset(cls.__name__, "buckets")
        buckets: list[VisualizationResponseTypeFacetsGroupFacetTypeBucket] | Unset = UNSET
        if _buckets is not UNSET:
            buckets = []
            for buckets_item_data in _buckets:
                buckets_item = VisualizationResponseTypeFacetsGroupFacetTypeBucket.from_dict(
                    buckets_item_data
                )

                buckets.append(buckets_item)

        visualization_response_type_facets_group_facet_type_results = cls(
            type_=type_,
            hit_count=hit_count,
            selected_hit_count=selected_hit_count,
            display_limit=display_limit,
            buckets=buckets,
        )

        visualization_response_type_facets_group_facet_type_results.additional_properties = d
        return visualization_response_type_facets_group_facet_type_results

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
