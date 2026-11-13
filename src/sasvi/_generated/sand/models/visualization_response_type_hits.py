# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.visualization_response_type import (
    VisualizationResponseType,
    check_visualization_response_type,
)
from .._tolerant import null_as_unset
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.visualization_response_type_hits_count import VisualizationResponseTypeHitsCount


T = TypeVar("T", bound="VisualizationResponseTypeHits")


@_attrs_define
class VisualizationResponseTypeHits:
    """The response parameters for the Hits visualization that returns the number of objects that matched the search
    criteria broken down by type. Can be presented to the user as a histogram.

        Attributes:
            type_ (VisualizationResponseType | Unset): The type of visualization. The value of this property determines
                which other properties are expected.
            hit_count (int | Unset): The total number of objects that matched the search criteria.
            hits_per_type (list[VisualizationResponseTypeHitsCount] | Unset): The number of objects that matched the search
                criteria broken down by type. This is an array rather than a map to preserve the order of the results. Ordered
                by descending hit count.
    """

    type_: VisualizationResponseType | Unset = UNSET
    hit_count: int | Unset = UNSET
    hits_per_type: list[VisualizationResponseTypeHitsCount] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        type_: str | Unset = UNSET
        if not isinstance(self.type_, Unset):
            type_ = self.type_

        hit_count = self.hit_count

        hits_per_type: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.hits_per_type, Unset):
            hits_per_type = []
            for hits_per_type_item_data in self.hits_per_type:
                hits_per_type_item = hits_per_type_item_data.to_dict()
                hits_per_type.append(hits_per_type_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if type_ is not UNSET:
            field_dict["type"] = type_
        if hit_count is not UNSET:
            field_dict["hitCount"] = hit_count
        if hits_per_type is not UNSET:
            field_dict["hitsPerType"] = hits_per_type

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.visualization_response_type_hits_count import (
            VisualizationResponseTypeHitsCount,  # noqa: PLC0415
        )

        d = dict(src_dict)
        _type_ = d.pop("type", UNSET)
        if _type_ is None:
            _type_ = null_as_unset(cls.__name__, "type")
        type_: VisualizationResponseType | Unset
        if isinstance(_type_, Unset):
            type_ = UNSET
        else:
            type_ = check_visualization_response_type(_type_)

        hit_count = d.pop("hitCount", UNSET)

        _hits_per_type = d.pop("hitsPerType", UNSET)
        if _hits_per_type is None:
            _hits_per_type = null_as_unset(cls.__name__, "hitsPerType")
        hits_per_type: list[VisualizationResponseTypeHitsCount] | Unset = UNSET
        if _hits_per_type is not UNSET:
            hits_per_type = []
            for hits_per_type_item_data in _hits_per_type:
                hits_per_type_item = VisualizationResponseTypeHitsCount.from_dict(
                    hits_per_type_item_data
                )

                hits_per_type.append(hits_per_type_item)

        visualization_response_type_hits = cls(
            type_=type_,
            hit_count=hit_count,
            hits_per_type=hits_per_type,
        )

        visualization_response_type_hits.additional_properties = d
        return visualization_response_type_hits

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
