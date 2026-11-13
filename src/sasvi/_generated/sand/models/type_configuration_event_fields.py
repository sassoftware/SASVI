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

T = TypeVar("T", bound="TypeConfigurationEventFields")


@_attrs_define
class TypeConfigurationEventFields:
    """The prescription for extracting each event field and an event's location value. The prescriptions can be static
    text, which is literal text not extracted from the object. In other words, the event field is populated with this
    exact value; a field specifier (the name of a field at the specified root level or a / delimited path to a field
    elsewhere in the object. Field paths can be relative to the root path or absolute paths (by starting with a /). Note
    these paths must end in a field containing a primitive value but like the root path cannot go via fields containing
    arrays. The event field is populated with the value of the specified field); or tokenized text (a combination of
    literal text and tokens. A token is specified with {} brackets between which is a field specifier. Tokens are
    replaced with field values when the event is extracted).

        Attributes:
            category (str | Unset): Optional static text defining the category for this event. This must be a unique value
                compared to other events defined for this object type.
            label (str | Unset): Optional tokenized text defining a short summary for this event.
            description (str | Unset): Optional tokenized text defining a longer summary for this event.
            point_timestamp (datetime.datetime | Unset): Optional tokenized text defining the point-in-time value for this
                event as an ISO formatted string. This is tokenized to allow the date and time portions of the ISO formatted
                string to be extracted from different fields.
            interval_start_timestamp (datetime.datetime | Unset): Optional tokenized text defining the interval start time
                for this event as an ISO formatted string. This is tokenized to allow the date and time portions of the ISO
                formatted string to be extracted from different fields.
            interval_end_timestamp (datetime.datetime | Unset): Optional tokenized text defining the interval end time for
                this event as an ISO formatted string. This is tokenized to allow the date and time portions of the ISO
                formatted string to be extracted from different fields.
            longitude (str | Unset): Optional field specifier for a field containing a valid longitude value to use when
                populating the location field for this event. (See the complete media type example.)
            latitude (str | Unset): Optional field specifier for a field containing a valid latitude value to use when
                populating the location field for this event. (See the complete media type example.)
            geo_json (str | Unset): Optional field specifier for a field containing valid GeoJSON to use when populating the
                location field for this event. (See the complete media type example.)
    """

    category: str | Unset = UNSET
    label: str | Unset = UNSET
    description: str | Unset = UNSET
    point_timestamp: datetime.datetime | Unset = UNSET
    interval_start_timestamp: datetime.datetime | Unset = UNSET
    interval_end_timestamp: datetime.datetime | Unset = UNSET
    longitude: str | Unset = UNSET
    latitude: str | Unset = UNSET
    geo_json: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        category = self.category

        label = self.label

        description = self.description

        point_timestamp: str | Unset = UNSET
        if not isinstance(self.point_timestamp, Unset):
            point_timestamp = self.point_timestamp.isoformat()

        interval_start_timestamp: str | Unset = UNSET
        if not isinstance(self.interval_start_timestamp, Unset):
            interval_start_timestamp = self.interval_start_timestamp.isoformat()

        interval_end_timestamp: str | Unset = UNSET
        if not isinstance(self.interval_end_timestamp, Unset):
            interval_end_timestamp = self.interval_end_timestamp.isoformat()

        longitude = self.longitude

        latitude = self.latitude

        geo_json = self.geo_json

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if category is not UNSET:
            field_dict["category"] = category
        if label is not UNSET:
            field_dict["label"] = label
        if description is not UNSET:
            field_dict["description"] = description
        if point_timestamp is not UNSET:
            field_dict["pointTimestamp"] = point_timestamp
        if interval_start_timestamp is not UNSET:
            field_dict["intervalStartTimestamp"] = interval_start_timestamp
        if interval_end_timestamp is not UNSET:
            field_dict["intervalEndTimestamp"] = interval_end_timestamp
        if longitude is not UNSET:
            field_dict["longitude"] = longitude
        if latitude is not UNSET:
            field_dict["latitude"] = latitude
        if geo_json is not UNSET:
            field_dict["geoJson"] = geo_json

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        category = d.pop("category", UNSET)

        label = d.pop("label", UNSET)

        description = d.pop("description", UNSET)

        _point_timestamp = d.pop("pointTimestamp", UNSET)
        if _point_timestamp is None:
            _point_timestamp = null_as_unset(cls.__name__, "pointTimestamp")
        point_timestamp: datetime.datetime | Unset
        if isinstance(_point_timestamp, Unset):
            point_timestamp = UNSET
        else:
            point_timestamp = datetime.datetime.fromisoformat(_point_timestamp)

        _interval_start_timestamp = d.pop("intervalStartTimestamp", UNSET)
        if _interval_start_timestamp is None:
            _interval_start_timestamp = null_as_unset(cls.__name__, "intervalStartTimestamp")
        interval_start_timestamp: datetime.datetime | Unset
        if isinstance(_interval_start_timestamp, Unset):
            interval_start_timestamp = UNSET
        else:
            interval_start_timestamp = datetime.datetime.fromisoformat(_interval_start_timestamp)

        _interval_end_timestamp = d.pop("intervalEndTimestamp", UNSET)
        if _interval_end_timestamp is None:
            _interval_end_timestamp = null_as_unset(cls.__name__, "intervalEndTimestamp")
        interval_end_timestamp: datetime.datetime | Unset
        if isinstance(_interval_end_timestamp, Unset):
            interval_end_timestamp = UNSET
        else:
            interval_end_timestamp = datetime.datetime.fromisoformat(_interval_end_timestamp)

        longitude = d.pop("longitude", UNSET)

        latitude = d.pop("latitude", UNSET)

        geo_json = d.pop("geoJson", UNSET)

        type_configuration_event_fields = cls(
            category=category,
            label=label,
            description=description,
            point_timestamp=point_timestamp,
            interval_start_timestamp=interval_start_timestamp,
            interval_end_timestamp=interval_end_timestamp,
            longitude=longitude,
            latitude=latitude,
            geo_json=geo_json,
        )

        type_configuration_event_fields.additional_properties = d
        return type_configuration_event_fields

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
