# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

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
    from ..models.visualization_response_type_map_cluster import VisualizationResponseTypeMapCluster


T = TypeVar("T", bound="VisualizationResponseTypeMap")


@_attrs_define
class VisualizationResponseTypeMap:
    """The response parameters for the Map visualization that returns geo data in the form of events extracted from the
    objects found in the search. An event captures what, when, where information. Events are extracted from objects as
    they are indexed. Before this visualization can be requested and preferably before any data is indexed (data can
    always be re-indexed when events configuration changes), an administrator needs to define which events to extract
    from each object type via the /admin/config endpoint.

        Attributes:
            type_ (VisualizationRequestType | Unset): The type of visualization. The value of this property determines which
                other properties are expected.
            view (list[list[float]] | Unset): The optional view as a geo bounded box. In other words, with the top left and
                bottom right coordinates. The first entry in each coordinate array should be the longitude and the second entry
                should be the latitude.
            max_features (int | Unset): The maximum number of features to return before the results are clustered. The
                default value is 10,000.
            hit_count (int | Unset): The number of objects found in the search that contain geo events.
            event_count (int | Unset): The number of geo events found in the search.
            feature_count (int | Unset): The number of features in the response.
            approx_global_feature_count (int | Unset): An approximation for the total number of features in the indexed
                objects.
            features (GeoJsonFeatureCollection | Unset): The GeoJSON feature collection returned as part of the Map
                visualization when the results are not clustered.
            clusters (list[VisualizationResponseTypeMapCluster] | Unset): The clusters when the results are clustered.
    """

    type_: VisualizationRequestType | Unset = UNSET
    view: list[list[float]] | Unset = UNSET
    max_features: int | Unset = UNSET
    hit_count: int | Unset = UNSET
    event_count: int | Unset = UNSET
    feature_count: int | Unset = UNSET
    approx_global_feature_count: int | Unset = UNSET
    features: GeoJsonFeatureCollection | Unset = UNSET
    clusters: list[VisualizationResponseTypeMapCluster] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        type_: str | Unset = UNSET
        if not isinstance(self.type_, Unset):
            type_ = self.type_

        view: list[list[float]] | Unset = UNSET
        if not isinstance(self.view, Unset):
            view = []
            for view_item_data in self.view:
                view_item = view_item_data

                view.append(view_item)

        max_features = self.max_features

        hit_count = self.hit_count

        event_count = self.event_count

        feature_count = self.feature_count

        approx_global_feature_count = self.approx_global_feature_count

        features: dict[str, Any] | Unset = UNSET
        if not isinstance(self.features, Unset):
            features = self.features.to_dict()

        clusters: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.clusters, Unset):
            clusters = []
            for clusters_item_data in self.clusters:
                clusters_item = clusters_item_data.to_dict()
                clusters.append(clusters_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if type_ is not UNSET:
            field_dict["type"] = type_
        if view is not UNSET:
            field_dict["view"] = view
        if max_features is not UNSET:
            field_dict["maxFeatures"] = max_features
        if hit_count is not UNSET:
            field_dict["hitCount"] = hit_count
        if event_count is not UNSET:
            field_dict["eventCount"] = event_count
        if feature_count is not UNSET:
            field_dict["featureCount"] = feature_count
        if approx_global_feature_count is not UNSET:
            field_dict["approxGlobalFeatureCount"] = approx_global_feature_count
        if features is not UNSET:
            field_dict["features"] = features
        if clusters is not UNSET:
            field_dict["clusters"] = clusters

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.geo_json_feature_collection import GeoJsonFeatureCollection  # noqa: PLC0415
        from ..models.visualization_response_type_map_cluster import (
            VisualizationResponseTypeMapCluster,  # noqa: PLC0415
        )

        d = dict(src_dict)
        _type_ = d.pop("type", UNSET)
        if _type_ is None:
            _type_ = null_as_unset(cls.__name__, "type")
        type_: VisualizationRequestType | Unset
        if isinstance(_type_, Unset):
            type_ = UNSET
        else:
            type_ = check_visualization_request_type(_type_)

        _view = d.pop("view", UNSET)
        if _view is None:
            _view = null_as_unset(cls.__name__, "view")
        view: list[list[float]] | Unset = UNSET
        if _view is not UNSET:
            view = []
            for view_item_data in _view:
                view_item = cast(list[float], view_item_data)

                view.append(view_item)

        max_features = d.pop("maxFeatures", UNSET)

        hit_count = d.pop("hitCount", UNSET)

        event_count = d.pop("eventCount", UNSET)

        feature_count = d.pop("featureCount", UNSET)

        approx_global_feature_count = d.pop("approxGlobalFeatureCount", UNSET)

        _features = d.pop("features", UNSET)
        if _features is None:
            _features = null_as_unset(cls.__name__, "features")
        features: GeoJsonFeatureCollection | Unset
        if isinstance(_features, Unset):
            features = UNSET
        else:
            features = GeoJsonFeatureCollection.from_dict(_features)

        _clusters = d.pop("clusters", UNSET)
        if _clusters is None:
            _clusters = null_as_unset(cls.__name__, "clusters")
        clusters: list[VisualizationResponseTypeMapCluster] | Unset = UNSET
        if _clusters is not UNSET:
            clusters = []
            for clusters_item_data in _clusters:
                clusters_item = VisualizationResponseTypeMapCluster.from_dict(clusters_item_data)

                clusters.append(clusters_item)

        visualization_response_type_map = cls(
            type_=type_,
            view=view,
            max_features=max_features,
            hit_count=hit_count,
            event_count=event_count,
            feature_count=feature_count,
            approx_global_feature_count=approx_global_feature_count,
            features=features,
            clusters=clusters,
        )

        visualization_response_type_map.additional_properties = d
        return visualization_response_type_map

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
