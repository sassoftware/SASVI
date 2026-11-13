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
    from ..models.geo_json_feature import GeoJsonFeature


T = TypeVar("T", bound="GeoJsonFeatureCollection")


@_attrs_define
class GeoJsonFeatureCollection:
    """The GeoJSON feature collection returned as part of the Map visualization when the results are not clustered.

    Attributes:
        type_ (str | Unset): The type of GeoJSON object, in this case FeatureCollection.
        features (list[GeoJsonFeature] | Unset): The map features.
    """

    type_: str | Unset = UNSET
    features: list[GeoJsonFeature] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        type_ = self.type_

        features: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.features, Unset):
            features = []
            for features_item_data in self.features:
                features_item = features_item_data.to_dict()
                features.append(features_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if type_ is not UNSET:
            field_dict["type"] = type_
        if features is not UNSET:
            field_dict["features"] = features

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.geo_json_feature import GeoJsonFeature  # noqa: PLC0415

        d = dict(src_dict)
        type_ = d.pop("type", UNSET)

        _features = d.pop("features", UNSET)
        if _features is None:
            _features = null_as_unset(cls.__name__, "features")
        features: list[GeoJsonFeature] | Unset = UNSET
        if _features is not UNSET:
            features = []
            for features_item_data in _features:
                features_item = GeoJsonFeature.from_dict(features_item_data)

                features.append(features_item)

        geo_json_feature_collection = cls(
            type_=type_,
            features=features,
        )

        geo_json_feature_collection.additional_properties = d
        return geo_json_feature_collection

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
