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
    from ..models.event import Event


T = TypeVar("T", bound="GeoJsonFeatureProperties")


@_attrs_define
class GeoJsonFeatureProperties:
    """The details about the events at this map location.

    Attributes:
        events (list[Event] | Unset): The events at this location.
        event_count (int | Unset): The number of events at this location.
        selected_event_count (int | Unset): The subset of events at this location that match the selection criteria in
            the search request.
    """

    events: list[Event] | Unset = UNSET
    event_count: int | Unset = UNSET
    selected_event_count: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        events: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.events, Unset):
            events = []
            for events_item_data in self.events:
                events_item = events_item_data.to_dict()
                events.append(events_item)

        event_count = self.event_count

        selected_event_count = self.selected_event_count

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if events is not UNSET:
            field_dict["events"] = events
        if event_count is not UNSET:
            field_dict["eventCount"] = event_count
        if selected_event_count is not UNSET:
            field_dict["selectedEventCount"] = selected_event_count

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.event import Event  # noqa: PLC0415

        d = dict(src_dict)
        _events = d.pop("events", UNSET)
        if _events is None:
            _events = null_as_unset(cls.__name__, "events")
        events: list[Event] | Unset = UNSET
        if _events is not UNSET:
            events = []
            for events_item_data in _events:
                events_item = Event.from_dict(events_item_data)

                events.append(events_item)

        event_count = d.pop("eventCount", UNSET)

        selected_event_count = d.pop("selectedEventCount", UNSET)

        geo_json_feature_properties = cls(
            events=events,
            event_count=event_count,
            selected_event_count=selected_event_count,
        )

        geo_json_feature_properties.additional_properties = d
        return geo_json_feature_properties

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
