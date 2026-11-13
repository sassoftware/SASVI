# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from .._tolerant import null_as_unset
from ..types import UNSET, Unset

T = TypeVar("T", bound="VisualizationResponseTypeMapCluster")


@_attrs_define
class VisualizationResponseTypeMapCluster:
    """A cluster of Map visualization results.

    Attributes:
        geohash (str | Unset): The geo hash string representing the location of this cluster.
        bounds (list[list[float]] | Unset): The geo bounded box (coordinates array) representing the location of this
            cluster.
        count (int | Unset): The number of events in this cluster.
        selected_count (int | Unset): The subset of events in this cluster that match the selection criteria in the
            search request.
    """

    geohash: str | Unset = UNSET
    bounds: list[list[float]] | Unset = UNSET
    count: int | Unset = UNSET
    selected_count: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        geohash = self.geohash

        bounds: list[list[float]] | Unset = UNSET
        if not isinstance(self.bounds, Unset):
            bounds = []
            for bounds_item_data in self.bounds:
                bounds_item = bounds_item_data

                bounds.append(bounds_item)

        count = self.count

        selected_count = self.selected_count

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if geohash is not UNSET:
            field_dict["geohash"] = geohash
        if bounds is not UNSET:
            field_dict["bounds"] = bounds
        if count is not UNSET:
            field_dict["count"] = count
        if selected_count is not UNSET:
            field_dict["selectedCount"] = selected_count

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        geohash = d.pop("geohash", UNSET)

        _bounds = d.pop("bounds", UNSET)
        if _bounds is None:
            _bounds = null_as_unset(cls.__name__, "bounds")
        bounds: list[list[float]] | Unset = UNSET
        if _bounds is not UNSET:
            bounds = []
            for bounds_item_data in _bounds:
                bounds_item = cast(list[float], bounds_item_data)

                bounds.append(bounds_item)

        count = d.pop("count", UNSET)

        selected_count = d.pop("selectedCount", UNSET)

        visualization_response_type_map_cluster = cls(
            geohash=geohash,
            bounds=bounds,
            count=count,
            selected_count=selected_count,
        )

        visualization_response_type_map_cluster.additional_properties = d
        return visualization_response_type_map_cluster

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
