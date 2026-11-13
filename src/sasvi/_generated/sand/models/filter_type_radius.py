# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="FilterTypeRadius")


@_attrs_define
class FilterTypeRadius:
    """Filters objects based on geo data in the form of events. Objects containing a geo event whose location intersects
    with the specified circle are included in the search results.

        Attributes:
            coordinates (list[float] | Unset): The coordinates of the center of the circle. The first array entry is the
                longitude and the second is the latitude.
            radius (str | Unset): The radius of the circle as a numerical value plus a suffix for the units. The supported
                units are miles (mi), yards (yd), feet (ft), inches (in), kilometers (km), meters (m), centimeters (cm),
                millimeters (mm), nautical miles (nmi). Meters are assumed if no units are specified.
    """

    coordinates: list[float] | Unset = UNSET
    radius: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        coordinates: list[float] | Unset = UNSET
        if not isinstance(self.coordinates, Unset):
            coordinates = self.coordinates

        radius = self.radius

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if coordinates is not UNSET:
            field_dict["coordinates"] = coordinates
        if radius is not UNSET:
            field_dict["radius"] = radius

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        coordinates = cast(list[float], d.pop("coordinates", UNSET))

        radius = d.pop("radius", UNSET)

        filter_type_radius = cls(
            coordinates=coordinates,
            radius=radius,
        )

        filter_type_radius.additional_properties = d
        return filter_type_radius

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
