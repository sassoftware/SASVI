# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from .._tolerant import null_as_unset
from ..types import UNSET, Unset

T = TypeVar("T", bound="Event")


@_attrs_define
class Event:
    """An event within the context of the Map and Time Line visualizations

    Attributes:
        version (int | Unset): The representation version (4).
        event_id (str | Unset): The unique identifier for the event.
        event_category (str | Unset): The category of the event.
        event_label (str | Unset): The summary label for the event.
        event_description (str | Unset): The description for the event.
        object_id (str | Unset): The unique identifier of the object from which the event was extracted.
        object_type (str | Unset): The type of the object from which the event was extracted.
        object_type_label (str | Unset): The localized display name for the object type.
        object_label (str | Unset): The summary label for the object.
        object_description (str | Unset): The description for the object.
        object_attachment_count (int | Unset): The number of attachments on the object.
        selected (bool | Unset): True if this event matches the selection criteria in the search request. Relevant only
            to the Map and Map Feature visualizations.
        group (str | Unset): The object identifier from the swim lane (used to group events according to their swim
            lane). Relevant only to the Time Line visualization.
        start_timestamp (datetime.datetime | Unset): The ISO formatted string for the start date time of the event.
            Relevant only to the Time Line visualization.
        end_timestamp (datetime.datetime | Unset): The ISO formatted string for the end date time of the event. This has
            the same value as start for events that have only a single date time value. Relevant only to the Time Line
            visualization.
    """

    version: int | Unset = UNSET
    event_id: str | Unset = UNSET
    event_category: str | Unset = UNSET
    event_label: str | Unset = UNSET
    event_description: str | Unset = UNSET
    object_id: str | Unset = UNSET
    object_type: str | Unset = UNSET
    object_type_label: str | Unset = UNSET
    object_label: str | Unset = UNSET
    object_description: str | Unset = UNSET
    object_attachment_count: int | Unset = UNSET
    selected: bool | Unset = UNSET
    group: str | Unset = UNSET
    start_timestamp: datetime.datetime | Unset = UNSET
    end_timestamp: datetime.datetime | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        version = self.version

        event_id = self.event_id

        event_category = self.event_category

        event_label = self.event_label

        event_description = self.event_description

        object_id = self.object_id

        object_type = self.object_type

        object_type_label = self.object_type_label

        object_label = self.object_label

        object_description = self.object_description

        object_attachment_count = self.object_attachment_count

        selected = self.selected

        group = self.group

        start_timestamp: str | Unset = UNSET
        if not isinstance(self.start_timestamp, Unset):
            start_timestamp = self.start_timestamp.isoformat()

        end_timestamp: str | Unset = UNSET
        if not isinstance(self.end_timestamp, Unset):
            end_timestamp = self.end_timestamp.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if version is not UNSET:
            field_dict["version"] = version
        if event_id is not UNSET:
            field_dict["eventId"] = event_id
        if event_category is not UNSET:
            field_dict["eventCategory"] = event_category
        if event_label is not UNSET:
            field_dict["eventLabel"] = event_label
        if event_description is not UNSET:
            field_dict["eventDescription"] = event_description
        if object_id is not UNSET:
            field_dict["objectId"] = object_id
        if object_type is not UNSET:
            field_dict["objectType"] = object_type
        if object_type_label is not UNSET:
            field_dict["objectTypeLabel"] = object_type_label
        if object_label is not UNSET:
            field_dict["objectLabel"] = object_label
        if object_description is not UNSET:
            field_dict["objectDescription"] = object_description
        if object_attachment_count is not UNSET:
            field_dict["objectAttachmentCount"] = object_attachment_count
        if selected is not UNSET:
            field_dict["selected"] = selected
        if group is not UNSET:
            field_dict["group"] = group
        if start_timestamp is not UNSET:
            field_dict["startTimestamp"] = start_timestamp
        if end_timestamp is not UNSET:
            field_dict["endTimestamp"] = end_timestamp

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        version = d.pop("version", UNSET)

        event_id = d.pop("eventId", UNSET)

        event_category = d.pop("eventCategory", UNSET)

        event_label = d.pop("eventLabel", UNSET)

        event_description = d.pop("eventDescription", UNSET)

        object_id = d.pop("objectId", UNSET)

        object_type = d.pop("objectType", UNSET)

        object_type_label = d.pop("objectTypeLabel", UNSET)

        object_label = d.pop("objectLabel", UNSET)

        object_description = d.pop("objectDescription", UNSET)

        object_attachment_count = d.pop("objectAttachmentCount", UNSET)

        selected = d.pop("selected", UNSET)

        group = d.pop("group", UNSET)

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

        event = cls(
            version=version,
            event_id=event_id,
            event_category=event_category,
            event_label=event_label,
            event_description=event_description,
            object_id=object_id,
            object_type=object_type,
            object_type_label=object_type_label,
            object_label=object_label,
            object_description=object_description,
            object_attachment_count=object_attachment_count,
            selected=selected,
            group=group,
            start_timestamp=start_timestamp,
            end_timestamp=end_timestamp,
        )

        event.additional_properties = d
        return event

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
