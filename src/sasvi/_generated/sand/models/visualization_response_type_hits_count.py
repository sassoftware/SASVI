# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="VisualizationResponseTypeHitsCount")


@_attrs_define
class VisualizationResponseTypeHitsCount:
    """The hit count for a single object type

    Attributes:
        type_ (str | Unset): The name of the object type.
        hit_count (int | Unset): The number of objects of this type that matched the search criteria.
    """

    type_: str | Unset = UNSET
    hit_count: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        type_ = self.type_

        hit_count = self.hit_count

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if type_ is not UNSET:
            field_dict["type"] = type_
        if hit_count is not UNSET:
            field_dict["hitCount"] = hit_count

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        type_ = d.pop("type", UNSET)

        hit_count = d.pop("hitCount", UNSET)

        visualization_response_type_hits_count = cls(
            type_=type_,
            hit_count=hit_count,
        )

        visualization_response_type_hits_count.additional_properties = d
        return visualization_response_type_hits_count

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
