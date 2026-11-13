# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.visualization_request_type import (
    VisualizationRequestType,
    check_visualization_request_type,
)
from ..models.visualization_response_type_timebar_interval import (
    VisualizationResponseTypeTimebarInterval,
    check_visualization_response_type_timebar_interval,
)
from .._tolerant import null_as_unset
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.visualization_response_type_timebar_bucket import (
        VisualizationResponseTypeTimebarBucket,
    )


T = TypeVar("T", bound="VisualizationResponseTypeTimebar")


@_attrs_define
class VisualizationResponseTypeTimebar:
    """The response parameters for the Time Bar visualization that returns the number of objects found in the search
    categorized by intervals of time where time-related data is in the form of events. An event captures what, when,
    where information. Events are extracted from objects as they are indexed. Before this visualization can be requested
    and preferably before any data is indexed (data can always be re-indexed when events configuration changes), an
    administrator needs to define which events to extract from each object type via the /admin/config endpoints. This
    visualization is intended to be presented as a date histogram with time on the X axis and the hit count on the Y
    axis. The X-axis units scale depending on the amount of time events in the search results.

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
            hit_count (int | Unset): The number of objects found in the search that have time events.
            event_count (int | Unset): The number of time events from the objects found in the search.
            global_min_time (datetime.datetime | Unset): The ISO formatted string for the minimum time value found in the
                search results.
            global_max_time (datetime.datetime | Unset): The ISO formatted string for the maximum time value found in the
                search results.
            interval (VisualizationResponseTypeTimebarInterval | Unset): The units for the X axis.
            interval_size (int | Unset): The units for the X axis in milliseconds.
            timebar_intervals (list[VisualizationResponseTypeTimebarBucket] | Unset): The number of objects found in the
                search that have time events. This is an array rather than a map to preserve the time order of the results.
    """

    type_: VisualizationRequestType | Unset = UNSET
    start_timestamp: datetime.datetime | Unset = UNSET
    end_timestamp: datetime.datetime | Unset = UNSET
    interval_count: int | Unset = UNSET
    geo_events_required: bool | Unset = UNSET
    hit_count: int | Unset = UNSET
    event_count: int | Unset = UNSET
    global_min_time: datetime.datetime | Unset = UNSET
    global_max_time: datetime.datetime | Unset = UNSET
    interval: VisualizationResponseTypeTimebarInterval | Unset = UNSET
    interval_size: int | Unset = UNSET
    timebar_intervals: list[VisualizationResponseTypeTimebarBucket] | Unset = UNSET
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

        hit_count = self.hit_count

        event_count = self.event_count

        global_min_time: str | Unset = UNSET
        if not isinstance(self.global_min_time, Unset):
            global_min_time = self.global_min_time.isoformat()

        global_max_time: str | Unset = UNSET
        if not isinstance(self.global_max_time, Unset):
            global_max_time = self.global_max_time.isoformat()

        interval: str | Unset = UNSET
        if not isinstance(self.interval, Unset):
            interval = self.interval

        interval_size = self.interval_size

        timebar_intervals: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.timebar_intervals, Unset):
            timebar_intervals = []
            for timebar_intervals_item_data in self.timebar_intervals:
                timebar_intervals_item = timebar_intervals_item_data.to_dict()
                timebar_intervals.append(timebar_intervals_item)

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
        if hit_count is not UNSET:
            field_dict["hitCount"] = hit_count
        if event_count is not UNSET:
            field_dict["eventCount"] = event_count
        if global_min_time is not UNSET:
            field_dict["globalMinTime"] = global_min_time
        if global_max_time is not UNSET:
            field_dict["globalMaxTime"] = global_max_time
        if interval is not UNSET:
            field_dict["interval"] = interval
        if interval_size is not UNSET:
            field_dict["intervalSize"] = interval_size
        if timebar_intervals is not UNSET:
            field_dict["timebarIntervals"] = timebar_intervals

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.visualization_response_type_timebar_bucket import (
            VisualizationResponseTypeTimebarBucket,  # noqa: PLC0415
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

        hit_count = d.pop("hitCount", UNSET)

        event_count = d.pop("eventCount", UNSET)

        _global_min_time = d.pop("globalMinTime", UNSET)
        if _global_min_time is None:
            _global_min_time = null_as_unset(cls.__name__, "globalMinTime")
        global_min_time: datetime.datetime | Unset
        if isinstance(_global_min_time, Unset):
            global_min_time = UNSET
        else:
            global_min_time = datetime.datetime.fromisoformat(_global_min_time)

        _global_max_time = d.pop("globalMaxTime", UNSET)
        if _global_max_time is None:
            _global_max_time = null_as_unset(cls.__name__, "globalMaxTime")
        global_max_time: datetime.datetime | Unset
        if isinstance(_global_max_time, Unset):
            global_max_time = UNSET
        else:
            global_max_time = datetime.datetime.fromisoformat(_global_max_time)

        _interval = d.pop("interval", UNSET)
        if _interval is None:
            _interval = null_as_unset(cls.__name__, "interval")
        interval: VisualizationResponseTypeTimebarInterval | Unset
        if isinstance(_interval, Unset):
            interval = UNSET
        else:
            interval = check_visualization_response_type_timebar_interval(_interval)

        interval_size = d.pop("intervalSize", UNSET)

        _timebar_intervals = d.pop("timebarIntervals", UNSET)
        if _timebar_intervals is None:
            _timebar_intervals = null_as_unset(cls.__name__, "timebarIntervals")
        timebar_intervals: list[VisualizationResponseTypeTimebarBucket] | Unset = UNSET
        if _timebar_intervals is not UNSET:
            timebar_intervals = []
            for timebar_intervals_item_data in _timebar_intervals:
                timebar_intervals_item = VisualizationResponseTypeTimebarBucket.from_dict(
                    timebar_intervals_item_data
                )

                timebar_intervals.append(timebar_intervals_item)

        visualization_response_type_timebar = cls(
            type_=type_,
            start_timestamp=start_timestamp,
            end_timestamp=end_timestamp,
            interval_count=interval_count,
            geo_events_required=geo_events_required,
            hit_count=hit_count,
            event_count=event_count,
            global_min_time=global_min_time,
            global_max_time=global_max_time,
            interval=interval,
            interval_size=interval_size,
            timebar_intervals=timebar_intervals,
        )

        visualization_response_type_timebar.additional_properties = d
        return visualization_response_type_timebar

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
