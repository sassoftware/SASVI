# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.visualization_request_type import (
    VisualizationRequestType,
    check_visualization_request_type,
)
from .._tolerant import null_as_unset
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.geo_json_feature_collection import GeoJsonFeatureCollection


T = TypeVar("T", bound="VisualizationResponseTypeMapFeature")


@_attrs_define
class VisualizationResponseTypeMapFeature:
    """The response parameters for the Map Feature visualization that returns more detailed information about the features
    and events at a given location. For use in conjunction with the Map visualization.

        Attributes:
            type_ (VisualizationRequestType | Unset): The type of visualization. The value of this property determines which
                other properties are expected.
            lat (float | Unset): The latitude of the map feature (extracted from the Map visualization in an earlier
                search).
            lon (float | Unset): The longitude of the map feature (extracted from the Map visualization in an earlier
                search).
            max_events (int | Unset): The maximum number of events to include in the response. Used to limit the information
                returned when the map feature consists of multiple events all at the same location.
            features (GeoJsonFeatureCollection | Unset): The GeoJSON feature collection returned as part of the Map
                visualization when the results are not clustered.
    """

    type_: VisualizationRequestType | Unset = UNSET
    lat: float | Unset = UNSET
    lon: float | Unset = UNSET
    max_events: int | Unset = UNSET
    features: GeoJsonFeatureCollection | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        type_: str | Unset = UNSET
        if not isinstance(self.type_, Unset):
            type_ = self.type_

        lat = self.lat

        lon = self.lon

        max_events = self.max_events

        features: dict[str, Any] | Unset = UNSET
        if not isinstance(self.features, Unset):
            features = self.features.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if type_ is not UNSET:
            field_dict["type"] = type_
        if lat is not UNSET:
            field_dict["lat"] = lat
        if lon is not UNSET:
            field_dict["lon"] = lon
        if max_events is not UNSET:
            field_dict["maxEvents"] = max_events
        if features is not UNSET:
            field_dict["features"] = features

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.geo_json_feature_collection import GeoJsonFeatureCollection  # noqa: PLC0415

        d = dict(src_dict)
        _type_ = d.pop("type", UNSET)
        if _type_ is None:
            _type_ = null_as_unset(cls.__name__, "type")
        type_: VisualizationRequestType | Unset
        if isinstance(_type_, Unset):
            type_ = UNSET
        else:
            type_ = check_visualization_request_type(_type_)

        lat = d.pop("lat", UNSET)

        lon = d.pop("lon", UNSET)

        max_events = d.pop("maxEvents", UNSET)

        _features = d.pop("features", UNSET)
        if _features is None:
            _features = null_as_unset(cls.__name__, "features")
        features: GeoJsonFeatureCollection | Unset
        if isinstance(_features, Unset):
            features = UNSET
        else:
            features = GeoJsonFeatureCollection.from_dict(_features)

        visualization_response_type_map_feature = cls(
            type_=type_,
            lat=lat,
            lon=lon,
            max_events=max_events,
            features=features,
        )

        visualization_response_type_map_feature.additional_properties = d
        return visualization_response_type_map_feature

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
