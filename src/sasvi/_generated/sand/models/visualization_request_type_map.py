# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.visualization_request_type import (
    VisualizationRequestType,
    check_visualization_request_type,
)
from .._tolerant import null_as_unset
from ..types import UNSET, Unset

T = TypeVar("T", bound="VisualizationRequestTypeMap")


@_attrs_define
class VisualizationRequestTypeMap:
    """The request parameters for the Map visualization that returns geo data in the form of events extracted from the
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
    """

    type_: VisualizationRequestType | Unset = UNSET
    view: list[list[float]] | Unset = UNSET
    max_features: int | Unset = UNSET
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

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if type_ is not UNSET:
            field_dict["type"] = type_
        if view is not UNSET:
            field_dict["view"] = view
        if max_features is not UNSET:
            field_dict["maxFeatures"] = max_features

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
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

        visualization_request_type_map = cls(
            type_=type_,
            view=view,
            max_features=max_features,
        )

        visualization_request_type_map.additional_properties = d
        return visualization_request_type_map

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
