# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.visualization_request_type import (
    VisualizationRequestType,
    check_visualization_request_type,
)
from .._tolerant import null_as_unset
from ..types import UNSET, Unset

T = TypeVar("T", bound="VisualizationRequestTypeTimebar")


@_attrs_define
class VisualizationRequestTypeTimebar:
    """The request parameters for the Time Bar visualization that returns the number of objects found in the search
    categorized by intervals of time where time-related data is in the form of events. An event captures what, when,
    where information. Events are extracted from objects as they are indexed. Before this visualization can be requested
    and preferably before any data is indexed (data can always be re-indexed when events configuration changes), an
    administrator needs to define which events to extract from each object type via the /admin/config endpoint. This
    visualization is intended to be presented as a date histogram with time on the X axis and the hit count on the Y
    axis. The X-axis units scale depending on the amount of time events between the earliest and latest date values.

        Attributes:
            type_ (VisualizationRequestType | Unset): The type of visualization. The value of this property determines which
                other properties are expected.
            start_timestamp (datetime.datetime | Unset): The ISO formatted string date value for the start of the view port.
                The earliest value in the results is used by default.
            end_timestamp (datetime.datetime | Unset): The ISO formatted string date value for the end of the view port. The
                latest value in the results is used by default.
            interval_count (int | Unset): The maximum number of intervals the client can support. This value along with the
                time range is used to calculate the optimal interval size.
            geo_events_required (bool | Unset): Whether the events must also contain geo data. The default value is false to
                include all time events. This setting is useful when displaying this visualization along side the Map
                visualization.
    """

    type_: VisualizationRequestType | Unset = UNSET
    start_timestamp: datetime.datetime | Unset = UNSET
    end_timestamp: datetime.datetime | Unset = UNSET
    interval_count: int | Unset = UNSET
    geo_events_required: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        type_: str | Unset = UNSET
        if not isinstance(self.type_, Unset):
            type_ = self.type_

        start_timestamp: str | Unset = UNSET
        if not isinstance(self.start_timestamp, Unset):
            start_timestamp = self.start_timestamp.isoformat()

        end_timestamp: str | Unset = UNSET
        if not isinstance(self.end_timestamp, Unset):
            end_timestamp = self.end_timestamp.isoformat()

        interval_count = self.interval_count

        geo_events_required = self.geo_events_required

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if type_ is not UNSET:
            field_dict["type"] = type_
        if start_timestamp is not UNSET:
            field_dict["startTimestamp"] = start_timestamp
        if end_timestamp is not UNSET:
            field_dict["endTimestamp"] = end_timestamp
        if interval_count is not UNSET:
            field_dict["intervalCount"] = interval_count
        if geo_events_required is not UNSET:
            field_dict["geoEventsRequired"] = geo_events_required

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

        _start_timestamp = d.pop("startTimestamp", UNSET)
        if _start_timestamp is None:
            _start_timestamp = null_as_unset(cls.__name__, "startTimestamp")
        start_timestamp: datetime.datetime | Unset
        if isinstance(_start_timestamp, Unset):
            start_timestamp = UNSET
        else:
            start_timestamp = datetime.datetime.fromisoformat(_start_timestamp)

        _end_timestamp = d.pop("endTimestamp", UNSET)
        if _end_timestamp is None:
            _end_timestamp = null_as_unset(cls.__name__, "endTimestamp")
        end_timestamp: datetime.datetime | Unset
        if isinstance(_end_timestamp, Unset):
            end_timestamp = UNSET
        else:
            end_timestamp = datetime.datetime.fromisoformat(_end_timestamp)

        interval_count = d.pop("intervalCount", UNSET)

        geo_events_required = d.pop("geoEventsRequired", UNSET)

        visualization_request_type_timebar = cls(
            type_=type_,
            start_timestamp=start_timestamp,
            end_timestamp=end_timestamp,
            interval_count=interval_count,
            geo_events_required=geo_events_required,
        )

        visualization_request_type_timebar.additional_properties = d
        return visualization_request_type_timebar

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
