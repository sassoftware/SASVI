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
from ..models.visualization_response_type_timeline_interval import (
    VisualizationResponseTypeTimelineInterval,
    check_visualization_response_type_timeline_interval,
)
from .._tolerant import null_as_unset
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.event import Event
    from ..models.visualization_request_order import VisualizationRequestOrder
    from ..models.visualization_response_type_timeline_swim_lane import (
        VisualizationResponseTypeTimelineSwimLane,
    )


T = TypeVar("T", bound="VisualizationResponseTypeTimeline")


@_attrs_define
class VisualizationResponseTypeTimeline:
    """The response parameters for the Time Line visualization that returns time-related data in the form of events
    extracted from the objects found in the search. An event captures what, when, where information. Events are
    extracted from objects as they are indexed. Before this visualization can be requested and preferably before any
    data is indexed (data can always be re-indexed when events configuration changes), an administrator needs to define
    which events to extract from each object type via the /admin/config endpoint. This visualization is intended to be
    presented as a series of charts or swim lanes, one per object, with time on the X axis and the events or swim lane
    entries relating to the current swim lane plotted at the appropriate points in time. The X axis units scale
    depending on the amount of swim lane entries. The swim lane entries can be individual events or clusters containing
    multiple events depending on the request parameters and the number of events within the same time interval.

        Attributes:
            type_ (VisualizationRequestType | Unset): The type of visualization. The value of this property determines which
                other properties are expected.
            start (int | Unset): The number of the first hit to include in the page of results. The very first hit is number
                1, which is assumed if the parameter is missing from the request.
            limit (int | Unset): The maximum number of hits to include in the page of results. The minimum acceptable value
                is 1 and the maximum is 500. The default value is 50, which is assumed if the parameter is missing from the
                request.
            order (VisualizationRequestOrder | Unset): The means by which the search results are to be ordered.
            start_timestamp (datetime.datetime | Unset): The ISO formatted string date value for the start of the view port.
                The earliest value in the results is used by default.
            end_timestamp (datetime.datetime | Unset): The ISO formatted string date value for the end of the view port. The
                latest value in the results is used by default.
            interval_count (int | Unset): The number of swim lane entries per interval of time to return un-clustered. The
                default value is 1.
            minimum_cluster_size (int | Unset): The minimum number of events required to compose a single cluster. The
                default value is 2.
            padding_factor (int | Unset): The amount of context relative to the horizontal view port as a multiple of the
                time range. This is to help clients with smoother scrolling.
            interval (VisualizationResponseTypeTimelineInterval | Unset): The units for the X axis.
            hit_count (int | Unset): The number of objects found in the search that have time events.
            event_count (int | Unset): The number of time events from the objects found in the search.
            global_min_time (datetime.datetime | Unset): The ISO formatted string for the minimum time value found in the
                search results.
            global_max_time (datetime.datetime | Unset): The ISO formatted string for the maximum time value found in the
                search results.
            min_time (datetime.datetime | Unset): The ISO formatted string for the minimum time value found in the current
                page of results.
            max_time (datetime.datetime | Unset): The ISO formatted string for the maximum time value found in the current
                page of results.
            swim_lanes (list[VisualizationResponseTypeTimelineSwimLane] | Unset): The objects found in the search that have
                time events.
            swim_lane_entries (list[Event] | Unset): The time events from the objects found in the search.
    """

    type_: VisualizationRequestType | Unset = UNSET
    start: int | Unset = UNSET
    limit: int | Unset = UNSET
    order: VisualizationRequestOrder | Unset = UNSET
    start_timestamp: datetime.datetime | Unset = UNSET
    end_timestamp: datetime.datetime | Unset = UNSET
    interval_count: int | Unset = UNSET
    minimum_cluster_size: int | Unset = UNSET
    padding_factor: int | Unset = UNSET
    interval: VisualizationResponseTypeTimelineInterval | Unset = UNSET
    hit_count: int | Unset = UNSET
    event_count: int | Unset = UNSET
    global_min_time: datetime.datetime | Unset = UNSET
    global_max_time: datetime.datetime | Unset = UNSET
    min_time: datetime.datetime | Unset = UNSET
    max_time: datetime.datetime | Unset = UNSET
    swim_lanes: list[VisualizationResponseTypeTimelineSwimLane] | Unset = UNSET
    swim_lane_entries: list[Event] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        type_: str | Unset = UNSET
        if not isinstance(self.type_, Unset):
            type_ = self.type_

        start = self.start

        limit = self.limit

        order: dict[str, Any] | Unset = UNSET
        if not isinstance(self.order, Unset):
            order = self.order.to_dict()

        start_timestamp: str | Unset = UNSET
        if not isinstance(self.start_timestamp, Unset):
            start_timestamp = self.start_timestamp.isoformat()

        end_timestamp: str | Unset = UNSET
        if not isinstance(self.end_timestamp, Unset):
            end_timestamp = self.end_timestamp.isoformat()

        interval_count = self.interval_count

        minimum_cluster_size = self.minimum_cluster_size

        padding_factor = self.padding_factor

        interval: str | Unset = UNSET
        if not isinstance(self.interval, Unset):
            interval = self.interval

        hit_count = self.hit_count

        event_count = self.event_count

        global_min_time: str | Unset = UNSET
        if not isinstance(self.global_min_time, Unset):
            global_min_time = self.global_min_time.isoformat()

        global_max_time: str | Unset = UNSET
        if not isinstance(self.global_max_time, Unset):
            global_max_time = self.global_max_time.isoformat()

        min_time: str | Unset = UNSET
        if not isinstance(self.min_time, Unset):
            min_time = self.min_time.isoformat()

        max_time: str | Unset = UNSET
        if not isinstance(self.max_time, Unset):
            max_time = self.max_time.isoformat()

        swim_lanes: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.swim_lanes, Unset):
            swim_lanes = []
            for swim_lanes_item_data in self.swim_lanes:
                swim_lanes_item = swim_lanes_item_data.to_dict()
                swim_lanes.append(swim_lanes_item)

        swim_lane_entries: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.swim_lane_entries, Unset):
            swim_lane_entries = []
            for swim_lane_entries_item_data in self.swim_lane_entries:
                swim_lane_entries_item = swim_lane_entries_item_data.to_dict()
                swim_lane_entries.append(swim_lane_entries_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if type_ is not UNSET:
            field_dict["type"] = type_
        if start is not UNSET:
            field_dict["start"] = start
        if limit is not UNSET:
            field_dict["limit"] = limit
        if order is not UNSET:
            field_dict["order"] = order
        if start_timestamp is not UNSET:
            field_dict["startTimestamp"] = start_timestamp
        if end_timestamp is not UNSET:
            field_dict["endTimestamp"] = end_timestamp
        if interval_count is not UNSET:
            field_dict["intervalCount"] = interval_count
        if minimum_cluster_size is not UNSET:
            field_dict["minimumClusterSize"] = minimum_cluster_size
        if padding_factor is not UNSET:
            field_dict["paddingFactor"] = padding_factor
        if interval is not UNSET:
            field_dict["interval"] = interval
        if hit_count is not UNSET:
            field_dict["hitCount"] = hit_count
        if event_count is not UNSET:
            field_dict["eventCount"] = event_count
        if global_min_time is not UNSET:
            field_dict["globalMinTime"] = global_min_time
        if global_max_time is not UNSET:
            field_dict["globalMaxTime"] = global_max_time
        if min_time is not UNSET:
            field_dict["minTime"] = min_time
        if max_time is not UNSET:
            field_dict["maxTime"] = max_time
        if swim_lanes is not UNSET:
            field_dict["swimLanes"] = swim_lanes
        if swim_lane_entries is not UNSET:
            field_dict["swimLaneEntries"] = swim_lane_entries

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.event import Event  # noqa: PLC0415
        from ..models.visualization_request_order import VisualizationRequestOrder  # noqa: PLC0415
        from ..models.visualization_response_type_timeline_swim_lane import (
            VisualizationResponseTypeTimelineSwimLane,  # noqa: PLC0415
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

        start = d.pop("start", UNSET)

        limit = d.pop("limit", UNSET)

        _order = d.pop("order", UNSET)
        if _order is None:
            _order = null_as_unset(cls.__name__, "order")
        order: VisualizationRequestOrder | Unset
        if isinstance(_order, Unset):
            order = UNSET
        else:
            order = VisualizationRequestOrder.from_dict(_order)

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

        minimum_cluster_size = d.pop("minimumClusterSize", UNSET)

        padding_factor = d.pop("paddingFactor", UNSET)

        _interval = d.pop("interval", UNSET)
        if _interval is None:
            _interval = null_as_unset(cls.__name__, "interval")
        interval: VisualizationResponseTypeTimelineInterval | Unset
        if isinstance(_interval, Unset):
            interval = UNSET
        else:
            interval = check_visualization_response_type_timeline_interval(_interval)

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

        _min_time = d.pop("minTime", UNSET)
        if _min_time is None:
            _min_time = null_as_unset(cls.__name__, "minTime")
        min_time: datetime.datetime | Unset
        if isinstance(_min_time, Unset):
            min_time = UNSET
        else:
            min_time = datetime.datetime.fromisoformat(_min_time)

        _max_time = d.pop("maxTime", UNSET)
        if _max_time is None:
            _max_time = null_as_unset(cls.__name__, "maxTime")
        max_time: datetime.datetime | Unset
        if isinstance(_max_time, Unset):
            max_time = UNSET
        else:
            max_time = datetime.datetime.fromisoformat(_max_time)

        _swim_lanes = d.pop("swimLanes", UNSET)
        if _swim_lanes is None:
            _swim_lanes = null_as_unset(cls.__name__, "swimLanes")
        swim_lanes: list[VisualizationResponseTypeTimelineSwimLane] | Unset = UNSET
        if _swim_lanes is not UNSET:
            swim_lanes = []
            for swim_lanes_item_data in _swim_lanes:
                swim_lanes_item = VisualizationResponseTypeTimelineSwimLane.from_dict(
                    swim_lanes_item_data
                )

                swim_lanes.append(swim_lanes_item)

        _swim_lane_entries = d.pop("swimLaneEntries", UNSET)
        if _swim_lane_entries is None:
            _swim_lane_entries = null_as_unset(cls.__name__, "swimLaneEntries")
        swim_lane_entries: list[Event] | Unset = UNSET
        if _swim_lane_entries is not UNSET:
            swim_lane_entries = []
            for swim_lane_entries_item_data in _swim_lane_entries:
                swim_lane_entries_item = Event.from_dict(swim_lane_entries_item_data)

                swim_lane_entries.append(swim_lane_entries_item)

        visualization_response_type_timeline = cls(
            type_=type_,
            start=start,
            limit=limit,
            order=order,
            start_timestamp=start_timestamp,
            end_timestamp=end_timestamp,
            interval_count=interval_count,
            minimum_cluster_size=minimum_cluster_size,
            padding_factor=padding_factor,
            interval=interval,
            hit_count=hit_count,
            event_count=event_count,
            global_min_time=global_min_time,
            global_max_time=global_max_time,
            min_time=min_time,
            max_time=max_time,
            swim_lanes=swim_lanes,
            swim_lane_entries=swim_lane_entries,
        )

        visualization_response_type_timeline.additional_properties = d
        return visualization_response_type_timeline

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
