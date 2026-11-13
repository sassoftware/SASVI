# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from .._tolerant import null_as_unset
from ..types import UNSET, Unset

T = TypeVar("T", bound="FilterTypePolygon")


@_attrs_define
class FilterTypePolygon:
    """Filters objects based on geo data in the form of events. Objects containing a geo event whose location intersects
    with the specified polygon are included in the search results.

        Attributes:
            coordinates (list[list[float]] | Unset): The coordinates of the polygon. The first entry in each coordinate
                array is the longitude and the second is the latitude. A minimum of three coordinates are required (which would
                create a triangle). Polygons should be closed. The first and last coordinates should be the same. If required,
                the service adds the first coordinate to the end of the array to achieve this.
    """

    coordinates: list[list[float]] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        coordinates: list[list[float]] | Unset = UNSET
        if not isinstance(self.coordinates, Unset):
            coordinates = []
            for coordinates_item_data in self.coordinates:
                coordinates_item = coordinates_item_data

                coordinates.append(coordinates_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if coordinates is not UNSET:
            field_dict["coordinates"] = coordinates

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        _coordinates = d.pop("coordinates", UNSET)
        if _coordinates is None:
            _coordinates = null_as_unset(cls.__name__, "coordinates")
        coordinates: list[list[float]] | Unset = UNSET
        if _coordinates is not UNSET:
            coordinates = []
            for coordinates_item_data in _coordinates:
                coordinates_item = cast(list[float], coordinates_item_data)

                coordinates.append(coordinates_item)

        filter_type_polygon = cls(
            coordinates=coordinates,
        )

        filter_type_polygon.additional_properties = d
        return filter_type_polygon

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
