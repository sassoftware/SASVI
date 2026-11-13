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
from .._tolerant import null_as_unset
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.visualization_request_order import VisualizationRequestOrder


T = TypeVar("T", bound="VisualizationRequestTypeTimeline")


@_attrs_define
class VisualizationRequestTypeTimeline:
    """The request parameters for the Time Line visualization that returns time-related data in the form of events
    extracted from the objects found in the search. An event captures what, when, where information. Events are
    extracted from objects as they are indexed. Before this visualization can be requested and preferably before any
    data is indexed (data can always be re-indexed when events configuration changes), an administrator needs to define
    which events to extract from each object type via the /admin/config endpoint. This visualization is intended to be
    presented as a series of charts or swim lanes, one per object, with time on the X axis and the events or swim lane
    entries relating to the current swim lane plotted at the appropriate points in time. The X axis units scale
    depending on the amount of swim lane entries between the earliest and latest date values. The swim lane entries can
    be individual events or clusters containing multiple events depending on the request parameters and the number of
    events within the same time interval.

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

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.visualization_request_order import VisualizationRequestOrder  # noqa: PLC0415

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

        visualization_request_type_timeline = cls(
            type_=type_,
            start=start,
            limit=limit,
            order=order,
            start_timestamp=start_timestamp,
            end_timestamp=end_timestamp,
            interval_count=interval_count,
            minimum_cluster_size=minimum_cluster_size,
            padding_factor=padding_factor,
        )

        visualization_request_type_timeline.additional_properties = d
        return visualization_request_type_timeline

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
