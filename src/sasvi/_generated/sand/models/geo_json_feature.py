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
    from ..models.geo_json_feature_geometry import GeoJsonFeatureGeometry
    from ..models.geo_json_feature_properties import GeoJsonFeatureProperties


T = TypeVar("T", bound="GeoJsonFeature")


@_attrs_define
class GeoJsonFeature:
    """A GeoJSON feature in the context of the Map visualization

    Attributes:
        type_ (str | Unset): The type of GeoJSON object, in this case Feature.
        geometry (GeoJsonFeatureGeometry | Unset): The GeoJSON object representing the location of this feature
            (normally a Point with a coordinates array).
        properties (GeoJsonFeatureProperties | Unset): The details about the events at this map location.
    """

    type_: str | Unset = UNSET
    geometry: GeoJsonFeatureGeometry | Unset = UNSET
    properties: GeoJsonFeatureProperties | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        type_ = self.type_

        geometry: dict[str, Any] | Unset = UNSET
        if not isinstance(self.geometry, Unset):
            geometry = self.geometry.to_dict()

        properties: dict[str, Any] | Unset = UNSET
        if not isinstance(self.properties, Unset):
            properties = self.properties.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if type_ is not UNSET:
            field_dict["type"] = type_
        if geometry is not UNSET:
            field_dict["geometry"] = geometry
        if properties is not UNSET:
            field_dict["properties"] = properties

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.geo_json_feature_geometry import GeoJsonFeatureGeometry  # noqa: PLC0415
        from ..models.geo_json_feature_properties import GeoJsonFeatureProperties  # noqa: PLC0415

        d = dict(src_dict)
        type_ = d.pop("type", UNSET)

        _geometry = d.pop("geometry", UNSET)
        if _geometry is None:
            _geometry = null_as_unset(cls.__name__, "geometry")
        geometry: GeoJsonFeatureGeometry | Unset
        if isinstance(_geometry, Unset):
            geometry = UNSET
        else:
            geometry = GeoJsonFeatureGeometry.from_dict(_geometry)

        _properties = d.pop("properties", UNSET)
        if _properties is None:
            _properties = null_as_unset(cls.__name__, "properties")
        properties: GeoJsonFeatureProperties | Unset
        if isinstance(_properties, Unset):
            properties = UNSET
        else:
            properties = GeoJsonFeatureProperties.from_dict(_properties)

        geo_json_feature = cls(
            type_=type_,
            geometry=geometry,
            properties=properties,
        )

        geo_json_feature.additional_properties = d
        return geo_json_feature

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
